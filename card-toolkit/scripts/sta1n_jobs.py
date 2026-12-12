#!/usr/bin/env python3
"""STA1N task API. No paid request without --generate. Key from env only.
python3 sta1n_jobs.py --self-test
STA1N_IMAGE_KEY=... python3 sta1n_jobs.py --generate --prompt 'landscape, forest' -o forest.png
"""
import argparse,json,os,time,urllib.request,urllib.parse,urllib.error,unittest

def run_job(params,call,timeout=300,interval=1,clock=time.monotonic,pause=time.sleep):
    start=clock()
    job=call('POST','/api/jobs',params)
    while True:
        status=job.get('status')
        if status=='failed': raise RuntimeError(str(job.get('error') or 'generation failed'))
        if status=='done':
            if job.get('imageUrl'): return job['imageUrl']
            if job.get('id'): return '/api/jobs/'+urllib.parse.quote(str(job['id']),safe='')+'/content?'+urllib.parse.urlencode({'token':params['token']})
            raise RuntimeError('done response has neither imageUrl nor id')
        if status not in ('queued','running'): raise RuntimeError('unknown job status: '+str(status))
        if not job.get('id'): raise RuntimeError('missing job id')
        if clock()-start>=timeout: raise TimeoutError('polling deadline reached; job may still be running; do not blindly resubmit')
        pause(interval)
        job=call('GET','/api/jobs/'+urllib.parse.quote(str(job['id']),safe='')+'?'+urllib.parse.urlencode({'token':params['token']}),None)

def self_test():
    class Tests(unittest.TestCase):
        def fake(self,seq):
            calls=[]
            def call(method,path,body):
                calls.append((method,path,body));return seq.pop(0)
            return call,calls
        def test_poll(self):
            f,c=self.fake([{'id':'a','status':'queued'},{'id':'a','status':'running'},{'id':'a','status':'done','imageUrl':'/x.png'}])
            self.assertEqual(run_job({'token':'FAKE'},f,pause=lambda _:None),'/x.png');self.assertEqual(len(c),3);self.assertEqual(c[0][0],'POST')
        def test_content(self):
            f,_=self.fake([{'id':'a','status':'done'}]);self.assertIn('/content?token=FAKE',run_job({'token':'FAKE'},f))
        def test_failed(self):
            f,_=self.fake([{'status':'failed','error':'denied'}])
            with self.assertRaises(RuntimeError):run_job({'token':'FAKE'},f)
        def test_bad_status(self):
            f,_=self.fake([{'status':'unknown'}])
            with self.assertRaises(RuntimeError):run_job({'token':'FAKE'},f)
        def test_timeout(self):
            f,c=self.fake([{'id':'a','status':'queued'}]);t=iter([0,301])
            with self.assertRaises(TimeoutError):run_job({'token':'FAKE'},f,clock=lambda:next(t))
            self.assertEqual(len(c),1)
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    return 0 if result.wasSuccessful() else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true');p.add_argument('--generate',action='store_true')
    p.add_argument('--prompt');p.add_argument('-o','--output',default='image.png')
    p.add_argument('--base',default='https://nai.sta1n.cn');p.add_argument('--model',default='nai-diffusion-4-5-full')
    p.add_argument('--artist',default='');p.add_argument('--negative',default='low quality, blurry, watermark, text')
    p.add_argument('--size',choices=['竖图','横图','方图'],default='竖图');p.add_argument('--timeout',type=float,default=300)
    a=p.parse_args()
    if a.self_test:return self_test()
    if not a.generate:p.error('use --self-test or explicitly --generate')
    if not a.prompt:p.error('--prompt is required')
    key=os.environ.get('STA1N_IMAGE_KEY')
    if not key:p.error('set STA1N_IMAGE_KEY in environment (do not paste it into command arguments)')
    base=a.base.rstrip('/')
    if urllib.parse.urlparse(base).scheme!='https':p.error('base must be https')
    def request(method,path,body=None):
        url=base+path
        data=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(url,data=data,method=method,headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
        except urllib.error.HTTPError as e:
            # No URLs, headers or server bodies in logs; they may echo token.
            raise RuntimeError('task API HTTP '+str(e.code)) from None
    params={'tag':a.prompt,'token':key,'model':a.model,'artist':a.artist,'negative':a.negative,'size':a.size,'steps':'40','scale':'6','cfg':'0','sampler':'k_dpmpp_2m_sde','nocache':'0','noise_schedule':'karras'}
    try:
        url=urllib.parse.urljoin(base+'/',run_job(params,request,timeout=a.timeout))
        if urllib.parse.urlparse(url).scheme!='https':raise RuntimeError('result URL must be https')
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=120) as r:blob=r.read()
        if not(blob.startswith(b'\x89PNG\r\n\x1a\n') or blob.startswith(b'\xff\xd8\xff') or (blob[:4]==b'RIFF' and blob[8:12]==b'WEBP')):raise RuntimeError('download is not a recognized PNG/JPEG/WebP image')
        target=os.path.abspath(a.output);os.makedirs(os.path.dirname(target),exist_ok=True)
        with open(target+'.tmp','wb') as f:f.write(blob)
        os.replace(target+'.tmp',target);print('Saved image:',target,'bytes:',len(blob));return 0
    except Exception as e:
        msg=str(e).replace(key,'[REDACTED]')
        # Avoid urllib exception URL leakage.
        print('Generation failed:',msg if isinstance(e,(RuntimeError,TimeoutError)) else type(e).__name__);return 1
if __name__=='__main__':raise SystemExit(main())
