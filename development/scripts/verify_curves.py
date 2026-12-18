"""Real worker acceptance suite for wide/long data and dual-axis PNG/SVG."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, time
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from PIL import Image

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--exe')
args = parser.parse_args()
suite = root/'work'/('curves-frozen' if args.exe else 'curves-source')/time.strftime('%Y%m%d-%H%M%S')
suite.mkdir(parents=True)
temperature = np.r_[np.linspace(25,100,32),np.linspace(100,25,32)]
frame = pd.DataFrame({'温度（°C）':temperature,'温度B（°C）':temperature+.2,
                      '电阻A（Ω）':np.exp((100-temperature)/15)*100,
                      '电阻B（Ω）':np.exp((98-temperature)/15)*110,
                      '电流（mA）':np.linspace(.1,2,64),
                      '日期':pd.date_range('2026-01-01',periods=64).strftime('%Y-%m-%d'),
                      '过程':['升温']*32+['降温']*32})
frame.loc[20,'电阻B（Ω）']=np.nan
for index in range(10): frame[f'R{index+1}（Ω）']=frame['电阻A（Ω）']*(1+index*.1)
source = suite/'多曲线_模拟测试.csv'
frame.to_csv(source,index=False,encoding='utf-8-sig')
zero = suite/'零值_模拟测试.csv'
zero_frame = frame.copy(); zero_frame.loc[0,'电流（mA）']=0
zero_frame.to_csv(zero,index=False,encoding='utf-8-sig')
def curve(y,axis='left',x='温度（°C）'):
    return {'x':x,'y':y,'axis':axis}
wide=[curve('电阻A（Ω）'),curve('电阻B（Ω）')]
dual=[curve('电阻A（Ω）'),curve('电流（mA）','right')]
labels={'x':'Temperature (°C)','left':'Resistance (Ω)','right':'Current (mA)'}
base={'source':str(source),'chart_types':['line_scatter'],'series':wide,'axis_labels':labels,'log_y':True}
cases=[('wide',{},None),
       ('dual',{'series':dual,'major_grid':True},None),
       ('independent_x',{'series':[wide[0],curve('电阻B（Ω）',x='温度B（°C）')]},None),
       ('grouped_wide',{'group':'过程'},None),
       ('dual_scatter',{'series':dual,'group':'过程','chart_types':['scatter'],'major_grid':True},None),
       ('dual_line_right_log',{'series':dual,'chart_types':['line'],'log_y':False,'log_y_right':True},None),
       ('date',{'series':[curve('电阻A（Ω）',x='日期'),curve('电阻B（Ω）',x='日期')],
                'axis_labels':{'x':'Date','left':'Resistance (Ω)'}},None),
       ('many',{'series':[curve(f'R{i+1}（Ω）') for i in range(10)]},None),
       ('only_right',{'series':[curve('电流（mA）','right')]},'左纵轴'),
       ('duplicate',{'series':[wide[0],wide[0]]},'重复'),
       ('mixed_x',{'series':[curve('电阻A（Ω）',x='日期'),wide[1]]},'混用'),
       ('right_zero',{'source':str(zero),'series':dual,'log_y_right':True},'大于零')]
command=[args.exe] if args.exe else [sys.executable,str(root/'app.py')]
records=[]
for name,extra,error in cases:
    job=suite/name; job.mkdir()
    request={**base,**extra}
    path=job/'request.json'; path.write_text(json.dumps(request,ensure_ascii=False),encoding='utf-8')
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
            assert len(result['charts'])==1
            chart=result['charts'][0]; style=chart['style']
            assert style['major_grid']==bool(request.get('major_grid'))
            assert style['dual_y']==any(s['axis']=='right' for s in request['series'])
            with Image.open(job/chart['png']) as image:
                assert abs(image.info['dpi'][0]-600)<1
                assert all(abs(px-mm/25.4*600)<2 for px,mm in zip(image.size,style['page_mm']))
                image.verify()
            ET.parse(job/chart['svg'])
            assert 'Glyph' not in (job/'worker.log').read_text(encoding='utf-8')
        record={'case':name,'passed':True,'job':str(job),'expected_success':error is None}
    except Exception as failure:
        record={'case':name,'passed':False,'job':str(job),'error':str(failure)}
    records.append(record); print(json.dumps(record,ensure_ascii=False),flush=True)
    if not record['passed']:break
report={'passed':len(records)==len(cases) and all(r['passed'] for r in records),'cases':records,'command':command}
(suite/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Report:',suite/'report.json',flush=True)
raise SystemExit(0 if report['passed'] else 1)
