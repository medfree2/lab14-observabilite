from pathlib import Path
import os,runpy
for line in Path('.env').read_text().splitlines():
    if line.startswith('API_KEY='):os.environ['API_KEY']=line.split('=',1)[1]
os.environ['CAPTURE_PAUSE']='1'
runpy.run_path('scripts/validate-observability.py',run_name='__main__')
