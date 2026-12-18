"""Explicit release ZIP: reviewed runtime files and official demo only."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, stat, sys, uuid, zipfile
parser=argparse.ArgumentParser(description='LucidGraph runtime ZIP export')
parser.add_argument('--zip',action='store_true')
parser.add_argument('--output-dir',type=Path)
args=parser.parse_args()
if not args.zip:
    print('需要分发时显式指定 --zip。')
    raise SystemExit(0)
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from desktop import __version__
bundle=root.parent if root.name=='development' else root
destination=(args.output_dir or root/'releases').resolve()
destination.mkdir(parents=True,exist_ok=True)
archive=destination/f'LucidGraph-{__version__}-Windows-x64.zip'
if archive.exists():raise SystemExit(f'目标文件已存在，未覆盖：{archive}')
def sha256(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
entries=[]
def add(path,relative):
    if path.is_symlink():raise RuntimeError(f'Unexpected link: {path}')
    path=path.resolve(strict=True)
    if not path.is_relative_to(bundle.resolve()):raise RuntimeError('Source outside project')
    attributes=path.stat().st_file_attributes if os.name=='nt' else 0
    if attributes & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0):raise RuntimeError(f'Unexpected link: {path}')
    if not path.is_file():raise RuntimeError(f'Missing runtime file: {path}')
    entries.append((path,PurePosixPath('LucidGraph')/relative))
add(bundle/'LucidGraph.exe',PurePosixPath('LucidGraph.exe'))
for name in ('_internal','licenses'):
    folder=bundle/name
    if not folder.is_dir():raise RuntimeError(f'Missing runtime folder: {name}')
    for path in sorted(folder.rglob('*')):
        if path.is_file():add(path,PurePosixPath(path.relative_to(bundle).as_posix()))
add(root/'docs/DISTRIBUTION_GUIDE.md',PurePosixPath('使用说明.md'))
demo=bundle/'samples/VO2_热滞回线_模拟.csv';metadata=root/'assets/vo2_sample.json'
info=json.loads(metadata.read_text(encoding='utf-8'))
if not info['synthetic'] or sha256(demo)!=info['data_sha256']:
    raise RuntimeError('Official demo differs from verified synthetic data; refusing to include it.')
add(demo,PurePosixPath('samples/VO2_热滞回线_模拟.csv'))
add(metadata,PurePosixPath('samples/VO2_热滞回线_模拟.json'))
waterfall_demo=bundle/'samples/变温拉曼光谱_3D瀑布_模拟.csv'
if waterfall_demo.is_file():
    add(waterfall_demo,PurePosixPath('samples/变温拉曼光谱_3D瀑布_模拟.csv'))
add(root/'docs/DISTRIBUTION_SAMPLE.md',PurePosixPath('samples/README.md'))
names=[str(name) for _,name in entries]
if len(names)!=len(set(names)):raise RuntimeError('Duplicate archive entry')
temporary=archive.with_name(archive.name+'.partial-'+uuid.uuid4().hex)
files=[]
try:
    with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as package:
        for index,(path,name) in enumerate(entries,1):
            package.write(path,str(name))
            files.append({'path':str(name),'bytes':path.stat().st_size,'sha256':sha256(path)})
            if index%2000==0:print(f'Packed {index}/{len(entries)} files',flush=True)
    temporary.rename(archive)
except BaseException:
    if temporary.exists():temporary.unlink()
    raise
manifest={'version':__version__,'archive':str(archive),'archive_bytes':archive.stat().st_size,
          'unpacked_bytes':sum(file['bytes'] for file in files),'sha256':sha256(archive),'files':files,
          'allowed_top_level':['LucidGraph.exe','_internal','samples','licenses','使用说明.md'],
          'official_demo_only':True,'user_data_included':False,'development_included':False}
reports=root/'releases';reports.mkdir(exist_ok=True)
(reports/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({key:value for key,value in manifest.items() if key!='files'},ensure_ascii=False,indent=2),flush=True)
