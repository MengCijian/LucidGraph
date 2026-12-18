"""Real-process acceptance for font/grid preferences and three fitting models."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, time
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from PIL import Image

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--exe');args=parser.parse_args()
suite=root/'work'/('fitting-frozen' if args.exe else 'fitting-source')/time.strftime('%Y%m%d-%H%M%S')
suite.mkdir(parents=True)
x=np.linspace(1,10,32)
frame=pd.DataFrame({'X':x,'线性Y':2.75*x+1.5,'指数Y':4.2*np.exp(.2*x),'对数Y':3.1*np.log(x)+7,
                    '分组Y':np.r_[2*x[:16]+1,4*x[16:]-3], '分组':['A']*16+['B']*16,
                    '日期':pd.date_range('2026-01-01',periods=32).strftime('%Y-%m-%d')})
source=suite/'拟合_模拟测试.csv';frame.to_csv(source,index=False,encoding='utf-8-sig')
bad=suite/'无效X_模拟测试.csv';bad_frame=frame.copy();bad_frame.loc[0,'X']=0;bad_frame.to_csv(bad,index=False,encoding='utf-8-sig')
constant=suite/'恒定X_模拟测试.csv';constant_frame=frame.copy();constant_frame['X']=1.;constant_frame.to_csv(constant,index=False,encoding='utf-8-sig')
def series(y,method='none',side='left',x='X'):
    return {'x':x,'y':y,'axis':side,'fit':method}
base={'source':str(source),'chart_types':['line_scatter'],'axis_labels':{'x':'X (a.u.)','left':'Y (a.u.)'},
      'series':[series('线性Y','linear')],'chinese_font':'SimSun','english_font':'Times New Roman'}
cases=[('linear',{},None),('exponential',{'series':[series('指数Y','exponential')]},None),
       ('logarithmic',{'series':[series('对数Y','logarithmic')]},None),
       ('grouped',{'series':[series('分组Y','linear')],'group':'分组'},None),
       ('dual_mixed',{'series':[series('线性Y','linear'),series('指数Y','exponential','right')],
                      'chart_types':['scatter'],'axis_labels':{'x':'X (a.u.)','left':'Linear Y','right':'Exponential Y'},'major_grid':True,'minor_grid':True},None),
       ('no_fit',{'series':[series('线性Y')]},None),
       ('minor_only',{'minor_grid':True},None),('major_only',{'major_grid':True},None),
       ('arial',{'chinese_font':'Arial','english_font':'Arial'},None),
       ('simsun_arial',{'chinese_font':'SimSun','english_font':'Arial'},None),
       ('fallback_times',{'chinese_font':'Arial','english_font':'Times New Roman'},None),
       ('statistical_style',{'chart_types':['heatmap'],'major_grid':True,'minor_grid':True},None),
       ('invalid_log_x',{'source':str(bad),'series':[series('对数Y','logarithmic')]},'大于零'),
       ('constant_x',{'source':str(constant)},'不同'),
       ('date_fit',{'series':[series('线性Y','linear',x='日期')]},'数值横坐标'),
       ('invalid_font',{'english_font':'invalid font'},'字体'),
       ('invalid_fit',{'series':[series('线性Y','invalid fit')]},'拟合')]
command=[args.exe] if args.exe else [sys.executable,str(root/'app.py')]
records=[]
for name,extra,error in cases:
    job=suite/name;job.mkdir();request={**base,**extra}
    path=job/'request.json';path.write_text(json.dumps(request,ensure_ascii=False),encoding='utf-8')
    before=hashlib.sha256(Path(request['source']).read_bytes()).hexdigest()
    env=os.environ.copy()
    if args.exe:
        for key in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','MPLCONFIGDIR'):env.pop(key,None)
        env['PATH']=str(Path(env.get('SystemRoot','C:/Windows'))/'System32')
    process=subprocess.run([*command,'--worker',str(path)],cwd=job,env=env,timeout=120,capture_output=True,creationflags=0x08000000)
    try:
        result=json.loads((job/'result.json').read_text(encoding='utf-8'))
        assert (result['state']=='success')==(error is None),result
        assert (process.returncode==0)==(error is None)
        assert hashlib.sha256(Path(request['source']).read_bytes()).hexdigest()==before
        if error:
            assert error in result['message'],result
        else:
            methods=[plan['fit'] for plan in request['series'] if plan['fit']!='none'] if 'heatmap' not in request['chart_types'] else []
            assert len(result['fits'])==len(methods)*(2 if request.get('group') else 1),result['fits']
            for fit in result['fits']:
                if fit['method']=='linear':
                    expected=2 if name=='grouped' and 'A' in fit['curve'] else (4 if name=='grouped' else 2.75)
                    assert abs(fit['parameters']['slope']-expected)<1e-8,fit
                elif fit['method']=='exponential':assert abs(fit['parameters']['rate']-.2)<1e-6,fit
                elif fit['method']=='logarithmic':assert abs(fit['parameters']['slope']-3.1)<1e-8,fit
            for chart in result['charts']:
                style=chart['style']
                assert style['major_grid']==bool(request.get('major_grid')) and style['minor_grid']==bool(request.get('minor_grid'))
                assert style['chinese_font']==request['chinese_font'] and style['english_font']==request['english_font']
                with Image.open(job/chart['png']) as image:
                    assert abs(image.info['dpi'][0]-600)<1
                    if name=='dual_mixed':
                        # Between raw scatter markers: only the fitted exponential
                        # should produce red pixels here. This catches stale twinx
                        # transforms in PNG even when the stored fit values are right.
                        with Image.open(job/chart['png']) as raster:
                            rgb=np.asarray(raster.convert('RGB'))
                        probe_x=1+(14+.5)*9/31
                        probe_y=4.2*np.exp(.2*probe_x)
                        low,high=4.2*np.exp(.2),4.2*np.exp(2)
                        ylim=(low-.05*(high-low),high+.05*(high-low))
                        px=int((17+(probe_x-.55)/9.9*65)/110*image.width)
                        py=int(image.height-(17+(probe_y-ylim[0])/(ylim[1]-ylim[0])*45)/70*image.height)
                        pixels=rgb[py-4:py+5,px-4:px+5]
                        assert ((pixels[:,:,0]>150)&(pixels[:,:,1]<100)&(pixels[:,:,2]<100)).any(),'PNG fit does not overlay predicted dual-axis position'
                    if name in ('exponential','logarithmic'):
                        with Image.open(job/chart['png']) as raster:
                            rgb=np.asarray(raster.convert('RGB'))
                        model=(lambda domain:4.2*np.exp(.2*domain)) if name=='exponential' else (lambda domain:3.1*np.log(domain)+7)
                        low,high=model(1),model(10)
                        ymin,ymax=low-.05*(high-low),high+.05*(high-low)
                        # A false endpoint chord is far from the nonlinear model.
                        # Test several dash phases so a gap cannot hide the error.
                        for fraction in (.35,.45,.55,.65):
                            domain=1+9*fraction;chord=low+(high-low)*fraction
                            px=int((17+(domain-.55)/9.9*65)/90*image.width)
                            py=int(image.height-(17+(chord-ymin)/(ymax-ymin)*45)/70*image.height)
                            pixels=rgb[py-6:py+7,px-6:px+7]
                            assert not ((pixels[:,:,2]>150)&(pixels[:,:,0]<100)&(pixels[:,:,1]<100)).any(),'PNG nonlinear fit collapsed to an endpoint chord'
                    image.verify()
                ET.parse(job/chart['svg'])
            assert 'Glyph' not in (job/'worker.log').read_text(encoding='utf-8')
        record={'case':name,'passed':True,'job':str(job),'expected_success':error is None}
    except Exception as failure:
        record={'case':name,'passed':False,'job':str(job),'error':str(failure)}
    records.append(record);print(json.dumps(record,ensure_ascii=False),flush=True)
    if not record['passed']:break
report={'passed':len(records)==len(cases) and all(r['passed'] for r in records),'cases':records,'command':command}
(suite/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Report:',suite/'report.json',flush=True)
raise SystemExit(0 if report['passed'] else 1)
