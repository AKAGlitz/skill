#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STA1N 一键生图（纯标准库，零第三方依赖）
========================================
端点：https://cdn.sta1n.cn/v1/chat/completions   （OpenAI 兼容 chat/completions）
模型：nai-diffusion-4-5-full:k_dpmpp_2m_sde      （--model 5 切 5-full）

最小用法
--------
  export STA1N_API_KEY=sk-xxxx
  python3 sta1n_image.py "1girl, hanfu, ancient chinese, palace"

常用
----
  python3 sta1n_image.py "提示词" -o out.png --size 竖图
  python3 sta1n_image.py "提示词" -o out.png --upload          # 顺带传 imgbb 拿直链
  python3 sta1n_image.py --batch jobs.json --dir ./out          # 批量
  python3 sta1n_image.py --check                                # 只验配置，不出图

密钥优先级（任选其一，先命中先用）
----------------------------------
  1. --key sk-xxx
  2. 环境变量 STA1N_API_KEY
  3. 配置文件：./config.yaml 或脚本同目录 config.yaml，字段 sta1n_api_key
  4. DSH 凭据：~/.dsh/.credentials.yaml 里的 refs.STA1N_API_KEY
  5. 纯文本：~/.config/sta1n/key.txt（整行就是密钥）

图床密钥（只有 --upload 时用得上，缺了不影响出图）
--------------------------------------------------
  --ibb-key / IMGBB_API_KEY / config.yaml 的 imgbb_api_key / DSH 凭据

三个必踩的坑
------------
  1. 不带 User-Agent 直接 403 —— 密钥没错也拒。脚本已带。
  2. 模型 ID 必须带采样器后缀 :k_dpmpp_2m_sde，少写就 400。
  3. 这个域名证书链在部分 Android 环境不完整，默认关校验（可用 --verify-ssl 打开）。
"""
import os, sys, json, ssl, re, time, base64, argparse
import urllib.request, urllib.error

BASE = os.environ.get('STA1N_BASE', 'https://cdn.sta1n.cn/v1/chat/completions')
IBB_API = 'https://api.imgbb.com/1/upload'
UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36')

MODELS = {'4.5': 'nai-diffusion-4-5-full:k_dpmpp_2m_sde',
          '5':   'nai-diffusion-5-full:k_dpmpp_2m_sde'}
SIZES = {'竖图': '竖图', '横图': '横图', '方图': '方图',
         'portrait': '竖图', 'landscape': '横图', 'square': '方图'}

DEFAULT_ARTIST = (
    "0.65::artist:ningen_mame，1.4::artist:deyui，artist:nikorashi-ka，"
    "1.8::artist:amukeer,1.2::artist:rella，1.8::artist:amukeer,"
    "2.5::artist:rafaelaaa,0.8::artist:maccha_(mochancc),"
    "1.2artist:mafuyu_(chibi21)::,"
    "25::masterpiece, best quality, absurdres, very aesthetic, detailed, highres ::，"
    "year 2025，perspective，2.5D，anime 3D，cel-shading，"
    "1.2::subsurface scattering, skin texture, skin pores, specular highlights::，"
    "2.5::photorealistic details::，1.6::immersive atmosphere::，"
    "professional lighting，volumetric lighting，soft shadows，"
    "very aesthetic, masterpiece, no text，"
    "masterpiece, best quality, aesthetic, absurdres, year 2025"
)
DEFAULT_NEG = (
    "close-up, extreme closeup, face focus, portrait, headshot, "
    "modern, contemporary, western clothes, jeans, tshirt, dress, gown, "
    "school uniform, necktie, blazer, sneakers, high heels, glasses, "
    "neon, electricity, plastic, car, phone, computer, "
    "text, watermark, signature, lowres, bad anatomy, extra fingers, "
    "extra limbs, deformed hands, blurry face, plastic skin, doll face, "
    "over-smoothed skin, Japanese anime style"
)

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_CANDIDATES = [os.path.join(os.getcwd(), 'config.yaml'),
                  os.path.join(HERE, 'config.yaml'),
                  os.path.join(HERE, '..', 'config.yaml')]
CRED_CANDIDATES = [os.path.expanduser('~/.dsh/.credentials.yaml'),
                   '/data/data/com.dsharnessmobile.shell/files/home/.dsh/.credentials.yaml',
                   os.path.expanduser('~/.config/dsh/.credentials.yaml')]
KEYFILE_CANDIDATES = [os.path.expanduser('~/.config/sta1n/key.txt'),
                      os.path.join(HERE, '..', 'key.txt')]


# ── 迷你 YAML：只认 `键: 值` 和 `refs:` 下面缩进一层，够用且不引依赖 ──
def mini_yaml(path):
    out, section = {}, None
    try:
        for raw in open(path, encoding='utf-8'):
            line = raw.split('#', 1)[0].rstrip()
            if not line.strip():
                continue
            if not line.startswith((' ', '\t')) and line.rstrip().endswith(':'):
                section = line.strip()[:-1]
                out.setdefault(section, {})
                continue
            if ':' in line:
                k, v = line.split(':', 1)
                k, v = k.strip().strip('"\''), v.strip().strip('"\'')
                if not v:
                    continue
                if line.startswith((' ', '\t')) and section:
                    out[section][k] = v
                else:
                    out[k] = v
    except Exception:
        return {}
    return out


def _from_cfg(name):
    for p in CFG_CANDIDATES:
        if not os.path.exists(p):
            continue
        cfg = mini_yaml(p)
        for src in (cfg, cfg.get('refs') or {}, cfg.get('sta1n') or {}):
            if isinstance(src, dict) and src.get(name):
                return src[name]
    return None


def _from_creds(name):
    for p in CRED_CANDIDATES:
        if not os.path.exists(p):
            continue
        cfg = mini_yaml(p)
        refs = cfg.get('refs') or {}
        if isinstance(refs, dict) and refs.get(name):
            return refs[name]
        if cfg.get(name):
            return cfg[name]
        try:
            for ln in open(p, encoding='utf-8'):
                if name in ln and ':' in ln:
                    v = ln.split(':', 1)[1].strip().strip('"\'')
                    if v:
                        return v
        except Exception:
            pass
    return None


def resolve(cli_val, env_name, cfg_name):
    if cli_val:
        return cli_val, '--参数'
    if os.environ.get(env_name):
        return os.environ[env_name], '环境变量 ' + env_name
    v = _from_cfg(cfg_name)
    if v:
        return v, 'config.yaml'
    v = _from_creds(cfg_name)
    if v:
        return v, 'DSH 凭据'
    if cfg_name == 'STA1N_API_KEY':
        for p in KEYFILE_CANDIDATES:
            if os.path.exists(p):
                v = open(p, encoding='utf-8').read().strip()
                if v and not v.startswith('#'):
                    return v, p
    return None, None


def _ctx(verify):
    if verify:
        return ssl.create_default_context()
    c = ssl.create_default_context()
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    return c


def build_text(prompt, artist, size, scale, cfg, neg):
    return (f"提示词:{prompt}\n"
            f"画师串:{artist}\n"
            f"尺寸:{size}\n"
            f"提示词引导值:{scale}\n"
            f"缩放引导值:{cfg}\n"
            f"负面提示词:{neg}")


def gen_once(prompt, key, size='竖图', model='4.5', artist=None, neg=None,
             scale=6, cfg=0, timeout=240, verify=False, base=None):
    body = {
        "model": MODELS.get(model, MODELS['4.5']),
        "messages": [{"role": "user", "content": build_text(
            prompt, artist or DEFAULT_ARTIST, SIZES.get(size, '竖图'),
            scale, cfg, neg if neg is not None else DEFAULT_NEG)}],
        "stream": False,
    }
    req = urllib.request.Request(
        base or BASE, data=json.dumps(body).encode('utf-8'),
        headers={'Authorization': 'Bearer ' + key,
                 'Content-Type': 'application/json',
                 'User-Agent': UA},
        method='POST')
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ctx(verify)) as r:
            raw = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')[:300]
        if e.code == 403:
            raise SystemExit('✗ 403 Forbidden：先确认密钥有效；若密钥没错，多半是 User-Agent 被剥了。\n  ' + detail)
        if e.code == 401:
            raise SystemExit('✗ 401 Unauthorized：密钥已失效或不匹配这个 baseURL。\n  ' + detail)
        raise SystemExit(f'✗ HTTP {e.code}：{detail}')
    j = json.loads(raw)
    content = (j.get('choices') or [{}])[0].get('message', {}).get('content', '') or ''
    m = (re.search(r'!\[[^\]]*\]\((https?://[^)]+)\)', content)
         or re.search(r'(https?://\S+\.(?:png|jpg|jpeg|webp))', content)
         or re.search(r'(https?://nai\.sta1n\.cn/\S+)', content))
    if not m:
        raise RuntimeError('返回里没有图片链接：' + content[:300])
    return m.group(1), round(time.time() - t, 1)


def download(url, path, timeout=120, verify=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout, context=_ctx(verify)) as r:
        data = r.read()
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)
    open(path, 'wb').write(data)
    return len(data)


def to_webp(path, q=90):
    """有 Pillow 就顺手转 WebP（1.5MB→约 145KB）；没有就原样留 PNG，不报错。"""
    try:
        from PIL import Image
    except ImportError:
        return path
    try:
        im = Image.open(path).convert('RGB')
        out = os.path.splitext(path)[0] + '.webp'
        im.save(out, 'WEBP', quality=int(q), method=6)
        if os.path.getsize(out) < os.path.getsize(path):
            os.remove(path)
            return out
        os.remove(out)
    except Exception:
        pass
    return path


def ibb_upload(path, name=None, key=None, timeout=240, verify=False):
    if not key:
        raise SystemExit('✗ 没有 imgbb 密钥：给 --ibb-key、设 IMGBB_API_KEY，或在 config.yaml 写 imgbb_api_key')
    b64 = base64.b64encode(open(path, 'rb').read()).decode()
    payload = {'key': key, 'image': b64}
    if name:
        payload['name'] = re.sub(r'[^A-Za-z0-9_-]', '_', str(name))[:60]
    req = urllib.request.Request(
        IBB_API, data=urllib.parse.urlencode(payload).encode(),
        headers={'User-Agent': UA}, method='POST')
    with urllib.request.urlopen(req, timeout=timeout, context=_ctx(verify)) as r:
        j = json.loads(r.read().decode('utf-8', 'replace'))
    if not j.get('success'):
        raise SystemExit('✗ imgbb 上传失败：' + json.dumps(j.get('error') or j, ensure_ascii=False)[:200])
    return j['data'].get('url'), j['data'].get('delete_url')


def run(prompt, a, key, out=None, ibb_name=None, ibb_key=None):
    last = None
    for _ in range(a.retry + 1):
        try:
            url, sec = gen_once(prompt, key, size=a.size, model=a.model,
                                artist=a.artist, neg=a.neg, scale=a.scale,
                                cfg=a.cfg, verify=a.verify_ssl)
            size_b = None
            if out:
                size_b = download(url, out, verify=a.verify_ssl)
                if not a.png:
                    w = to_webp(out, a.webp_q)
                    if w != out:
                        out = w
                        size_b = os.path.getsize(out)
            if a.quiet:
                print(f"{out or ''}\t{url}")
            else:
                print(f"✓ {sec}s  {url}")
                if out:
                    print(f"  → {out}  ({size_b:,} B)")
            if a.upload and out:
                iu, idel = ibb_upload(out, name=ibb_name or os.path.basename(out).rsplit('.', 1)[0],
                                      key=ibb_key, verify=a.verify_ssl)
                print(f"  图床 {iu}")
                if idel and not a.quiet:
                    print(f"  删除 {idel}")
            return url
        except SystemExit:
            raise
        except Exception as e:
            last = e
            if not a.quiet:
                print(f"  ! 第 {_ + 1} 次失败：{e}", file=sys.stderr)
            time.sleep(2)
    raise SystemExit(f'✗ 重试 {a.retry} 次仍失败：{last}')


def main():
    ap = argparse.ArgumentParser(description='STA1N 一键生图（纯标准库）')
    ap.add_argument('prompt', nargs='?', help='提示词；- 表示从 stdin 读')
    ap.add_argument('--key', help='STA1N 密钥')
    ap.add_argument('--ibb-key', help='imgbb 密钥（仅 --upload 需要）')
    ap.add_argument('--base', help='覆盖接口地址')
    ap.add_argument('--size', default='竖图', choices=list(SIZES.keys()))
    ap.add_argument('--model', default='4.5', choices=['4.5', '5'])
    ap.add_argument('--artist', default=None)
    ap.add_argument('--neg', default=None)
    ap.add_argument('--scale', type=float, default=6)
    ap.add_argument('--cfg', type=float, default=0)
    ap.add_argument('-o', '--out', help='输出路径（不给只返回链接）')
    ap.add_argument('--dir', help='批量模式输出目录')
    ap.add_argument('--batch', help='批量 JSON： [{"name":"","prompt":"","size":""}]')
    ap.add_argument('--retry', type=int, default=2)
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--upload', action='store_true', help='生成后传 imgbb')
    ap.add_argument('--png', action='store_true', help='保留 PNG（默认有 Pillow 就转 WebP）')
    ap.add_argument('--webp-q', type=int, default=90)
    ap.add_argument('--verify-ssl', action='store_true')
    ap.add_argument('--upload-only', metavar='图片路径',
                    help='不生成，只把本地已有图片传 imgbb 拿直链')
    ap.add_argument('--check', action='store_true', help='只打印配置解析结果，不出图')
    a = ap.parse_args()

    if a.base:
        globals()['BASE'] = a.base
    key, src = resolve(a.key, 'STA1N_API_KEY', 'STA1N_API_KEY')
    ibb_key, ibb_src = resolve(a.ibb_key, 'IMGBB_API_KEY', 'IMGBB_API_KEY')

    if a.check:
        print('接口地址 :', BASE)
        print('模型(4.5):', MODELS['4.5'])
        print('模型(5)  :', MODELS['5'])
        print('生图密钥 :', ('已就绪（来源：%s，尾部 %s）' % (src, key[-4:])) if key else '★ 未找到')
        print('图床密钥 :', ('已就绪（来源：%s）' % ibb_src) if ibb_key else '未配置（只有 --upload 需要）')
        print('Pillow   :', '可用，默认转 WebP' if _has_pil() else '不可用，输出 PNG')
        sys.exit(0 if key else 2)

    if not key:
        raise SystemExit('✗ 找不到 STA1N 密钥。三选一：--key sk-xxx ／ export STA1N_API_KEY=sk-xxx ／ config.yaml 写 sta1n_api_key: sk-xxx')

    if a.upload_only:
        iu, idel = ibb_upload(a.upload_only, name=os.path.basename(a.upload_only).rsplit('.', 1)[0],
                              key=ibb_key, verify=a.verify_ssl)
        print(iu)
        if idel:
            print('删除链接:', idel)
        return

    if a.batch:
        jobs = json.load(open(a.batch, encoding='utf-8'))
        outdir = a.dir or '.'
        for i, job in enumerate(jobs, 1):
            name = job.get('name') or f'img_{i:03d}'
            out = os.path.join(outdir, name + '.png')
            a.size = job.get('size', a.size)
            print(f"[{i}/{len(jobs)}] {name}")
            run(job['prompt'], a, key, out=out, ibb_name=name, ibb_key=ibb_key)
        return

    prompt = a.prompt
    if prompt == '-' or (prompt is None and not sys.stdin.isatty()):
        prompt = sys.stdin.read().strip()
    if not prompt:
        ap.error('缺少提示词')
    run(prompt, a, key, out=a.out, ibb_key=ibb_key)


def _has_pil():
    try:
        import PIL  # noqa
        return True
    except ImportError:
        return False


if __name__ == '__main__':
    import urllib.parse  # noqa: E402  (ibb_upload 用)
    main()
