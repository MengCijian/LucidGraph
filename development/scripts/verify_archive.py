"""Validate the actual ZIP, then run the extracted EXE in a Chinese/space path."""
from pathlib import Path, PurePosixPath
import hashlib,json,os,subprocess,time,zipfile
import xml.etree.ElementTree as ET
from PIL import Image
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'releases/manifest.json').read_text(encoding='utf-8'))
archive=Path(manifest['archive'])
def sha256(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
assert sha256(archive)==manifest['sha256']
destination=root/'work'/('发布验证 中文 空格-'+time.strftime('%Y%m%d-%H%M%S'))
destination.mkdir(parents=True)
expected={file['path']:file for file in manifest['files']}
with zipfile.ZipFile(archive) as package:
    assert package.testzip() is None,'ZIP CRC failure'
    assert set(package.namelist())==set(expected),'Archive manifest mismatch'
    for name in package.namelist():
        parts=PurePosixPath(name).parts
        assert len(parts)>=2 and parts[0]=='LucidGraph' and parts[1] in manifest['allowed_top_level'],name
        assert (destination/name).resolve().is_relative_to(destination.resolve()),name
        assert not any(part in ('.git','.venv','.runtime','development','data','__pycache__') for part in parts[:2]),name
    assert {name for name in package.namelist() if name.startswith('LucidGraph/samples/')}=={
        'LucidGraph/samples/README.md','LucidGraph/samples/VO2_热滞回线_模拟.csv','LucidGraph/samples/VO2_热滞回线_模拟.json','LucidGraph/samples/变温拉曼光谱_3D瀑布_模拟.csv'}
    package.extractall(destination)
for name,file in expected.items():
    path=destination/name
    assert path.stat().st_size==file['bytes'] and sha256(path)==file['sha256'],name
bundle=destination/'LucidGraph';exe=bundle/'LucidGraph.exe'
assert not (bundle/'data').exists() and not (bundle/'development').exists()
env=os.environ.copy()
for key in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','MPLCONFIGDIR'):env.pop(key,None)
env['PATH']=str(Path(env.get('SystemRoot','C:/Windows'))/'System32')
env['PYTHONNOUSERSITE']='1';env['QT_QPA_PLATFORM']='offscreen'
screenshot=root/'work/portable-archive-ui.png'
started=time.monotonic()
p=subprocess.run([str(exe),'--ui-smoke',str(screenshot)],cwd=bundle,env=env,capture_output=True,timeout=180,creationflags=0x08000000)
(root/'work/portable-archive-launch.log').write_bytes(p.stdout+b'\n'+p.stderr)
assert p.returncode==0,p.stderr.decode('utf-8',errors='replace')
ui=json.loads(screenshot.with_suffix('.json').read_text(encoding='utf-8'))
assert ui['success'] and ui['frozen'] and ui['title']=='LucidGraph'
result=json.loads((Path(ui['job_dir'])/'result.json').read_text(encoding='utf-8'))
assert result['input']['synthetic_data'] and len(result['charts'])==1
for key in ('autoviz_origin','pandas_origin','matplotlib_origin'):
    assert Path(result['runtime'][key]).is_relative_to(bundle/'_internal'),result['runtime'][key]
assert Path(result['input']['file']).is_relative_to(bundle/'samples')
# Exercise the newly shipped numerical fitting paths, with synthetic test input
# outside the bundle. The source ZIP is never rebuilt from this tested folder.
import numpy as np
import pandas as pd
x=np.linspace(1,10,16)
source=destination/'验证_模拟.csv'
pd.DataFrame({'X':x,'线性':2.5*x+1,'指数':4*np.exp(.2*x),'对数':3*np.log(x)+2}).to_csv(source,index=False,encoding='utf-8-sig')
job=destination/'fit-test';job.mkdir()
request={'source':str(source),'chart_types':['scatter'],'major_grid':True,'minor_grid':True,
         'chinese_font':'SimSun','english_font':'Times New Roman',
         'axis_labels':{'x':'X','left':'Y'},'series':[{'x':'X','y':label,'fit':method} for label,method in [('线性','linear'),('指数','exponential'),('对数','logarithmic')]]}
(job/'request.json').write_text(json.dumps(request,ensure_ascii=False),encoding='utf-8')
p=subprocess.run([str(exe),'--worker',str(job/'request.json')],cwd=bundle,env=env,capture_output=True,timeout=120,creationflags=0x08000000)
fit=json.loads((job/'result.json').read_text(encoding='utf-8'))
assert p.returncode==0 and fit['state']=='success',fit
assert len(fit['fits'])==3
by_method={record['method']:record for record in fit['fits']}
assert abs(by_method['linear']['parameters']['slope']-2.5)<1e-8
assert abs(by_method['exponential']['parameters']['rate']-.2)<1e-6
assert abs(by_method['logarithmic']['parameters']['slope']-3)<1e-8
for current,base in ((result,Path(ui['job_dir'])),(fit,job)):
    for chart in current['charts']:
        with Image.open(base/chart['png']) as image:
            assert abs(image.info['dpi'][0]-600)<1;image.verify()
        ET.parse(base/chart['svg'])
assert sha256(archive)==manifest['sha256'],'Archive changed during runtime testing'
report={'passed':True,'archive':str(archive),'archive_bytes':archive.stat().st_size,'sha256':manifest['sha256'],
        'file_count':len(expected),'extracted_to':str(destination),'screenshot':str(screenshot),
        'synthetic_demo_passed':True,'linear_exponential_logarithmic_fits_passed':True,
        'all_file_hashes_verified':True,'only_runtime_files_and_official_demo':True,
        'development_or_user_data_in_archive':False,'no_external_python_paths':True,
        'seconds':round(time.monotonic()-started,2),'clean_windows_vm_tested':False,
        'notes':'实际解压并在当前 Windows 电脑测试，未使用干净虚拟机。'}
(root/'work/portable-archive-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
