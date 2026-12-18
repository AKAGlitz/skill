// 面板逻辑离线测试：用 jsdom 伪造 RP-Hub 宿主，验证开关是否改「状态板内容」并落盘。
// 运行：NODE_PATH=/tmp/node_modules node test_panel.cjs
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const panelHtml = fs.readFileSync(path.join(__dirname, 'panel.html'), 'utf8');
const stateEntry = {
  comment: '[实验::状态板] 当前合约',
  content: '【合约状态板 · 真身常驻】\n【开关】\n已开启：无\n未开启：临期合约、环境压制、兵行险着\n',
  keys: [], constant: true, enabled: true,
};
const vm = {
  worldInfo: [stateEntry],
  chatHistory: [],
  characters: [],
  currentCharacter: { uuid: 'test-char', worldInfo: [] },
  currentCharacterIndex: 0,
  isGenerating: false,
  isReceiving: false,
};
const saved = {};
const hostWindow = {
  document: { querySelector: (sel) => (sel === '#app' ? { _vnode: { component: { proxy: vm } } } : null) },
  RPHubStorage: {
    setStoredValue: (key, value) => { saved[key] = JSON.parse(JSON.stringify(value)); return Promise.resolve(true); },
    unwrapForStorage: (v) => v,
  },
};

const boot = () => {
  const dom = new JSDOM(panelHtml, { runScripts: 'outside-only', url: 'https://example.test/' });
  Object.defineProperty(dom.window, 'parent', { value: hostWindow, configurable: true });
  Object.defineProperty(dom.window, 'frameElement', { value: { style: {} }, configurable: true });
  dom.window.eval(panelHtml.match(/<script>([\s\S]*?)<\/script>/)[1]);
  return dom;
};
const dom = boot();
const doc = dom.window.document;
const chips = () => [...doc.querySelectorAll('.chip')];
const onNames = () => chips().filter((c) => c.className.includes('on')).map((c) => c.textContent);
const board = () => vm.worldInfo.find((e) => e.comment.includes('[实验::状态板]')).content;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  let fail = 0;
  const check = (ok, msg) => { console.log((ok ? 'PASS ' : 'FAIL ') + msg); if (!ok) fail++; };

  check(chips().length === 3, '渲染出 3 个预选合约按钮');
  check(onNames().length === 0, '初始没有开启项');

  chips().find((c) => c.textContent === '临期合约').dispatchEvent(new dom.window.Event('click'));
  check(onNames().join(',') === '临期合约', '点击后 UI 显示已开启');
  check(board().includes('【开关】临期合约'), '状态板【开关】行已写入');
  check(board().includes('▸ 临期合约：'), '状态板带出合约细则');
  check(!!saved.worldinfo, '调用 RPHubStorage 落盘 worldinfo');
  check(saved.worldinfo.find((e) => e.comment.includes('[实验::状态板]')).content.includes('【开关】临期合约'), '落盘内容与内存一致');

  vm.chatHistory.push({ id: 'm1', role: 'assistant', content: '正文。\n〖合约变更〗+环境压制 -临期合约' });
  await sleep(1700);
  check(onNames().join(',') === '环境压制', 'AI 标记被面板解析并改写状态板');
  check(board().includes('【开关】环境压制'), '标记结果写入状态板');

  vm.chatHistory.push({ id: 'm2', role: 'assistant', content: '没有变化的普通回复。' });
  await sleep(1700);
  check(onNames().join(',') === '环境压制', '普通回复不会重复应用标记');

  vm.chatHistory.push({ id: 'm3', role: 'assistant', content: '雾起。\n〖合约变更〗+迷雾诅咒=能见度骤降 方向感失效' });
  await sleep(1700);
  check(onNames().includes('迷雾诅咒'), '列表外的新合约也能被开启');
  check(board().includes('▸ 迷雾诅咒：能见度骤降 方向感失效'), '新合约自带细则被写进状态板');

  doc.getElementById('addName').value = '手写合约';
  doc.getElementById('addDesc').value = '手动添加的细则';
  doc.getElementById('addBtn').dispatchEvent(new dom.window.Event('click'));
  check(onNames().includes('手写合约'), '面板输入框能添加自定义合约');
  check(board().includes('▸ 手写合约：手动添加的细则'), '手写细则进入状态板');

  const dom2 = boot();
  const on2 = [...dom2.window.document.querySelectorAll('.chip')].filter((c) => c.className.includes('on')).map((c) => c.textContent);
  check(on2.sort().join(',') === ['手写合约', '环境压制', '迷雾诅咒'].sort().join(','), '重新渲染后从状态板恢复全部开启项');

  const undoBtn = doc.getElementById('undoBtn');
  check(!!undoBtn, '渲染出撤回按钮');
  check(undoBtn.disabled === false, '有历史时撤回按钮可用');
  const beforeUndo = board();
  undoBtn.dispatchEvent(new dom.window.Event('click'));
  check(board() !== beforeUndo, '撤回后状态板内容变化');
  check(!onNames().includes('手写合约'), '撤回移除了最后一次添加');
  check(undoBtn.disabled === false, '撤回后仍有更早的历史');

  chips().find((c) => c.textContent === '环境压制').dispatchEvent(new dom.window.Event('click'));
  check(!onNames().includes('环境压制'), '再次点击可关闭合约');
  undoBtn.dispatchEvent(new dom.window.Event('click'));
  check(onNames().includes('环境压制'), '撤回恢复了刚关闭的合约');

  let guard = 0;
  while (!undoBtn.disabled && guard++ < 50) undoBtn.dispatchEvent(new dom.window.Event('click'));
  check(undoBtn.disabled, '撤回到底后按钮禁用');
  check(onNames().length === 0, '撤回到底后回到初始空状态');

  console.log(fail ? `\n${fail} FAILED` : '\nALL PASS');
  process.exit(fail ? 1 : 0);
})();
