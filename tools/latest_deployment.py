"""Resolve last active successful github-pages deployment through GitHub API, not current main or site JSON."""
import json, os, re, subprocess, sys
repo=os.environ['GITHUB_REPOSITORY']
if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo):raise ValueError('invalid repository')
def api(path):
 return json.loads(subprocess.check_output(['gh','api',path],text=True))
for page in range(1,11):
 ds=api(f'repos/{repo}/deployments?environment=github-pages&per_page=100&page={page}')
 for d in ds:
  stats=api(f'repos/{repo}/deployments/{d["id"]}/statuses?per_page=1')
  if not stats or stats[0]['state']!='success':continue
  sha=d['sha']
  if not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError('unexpected SHA')
  print(sha);raise SystemExit(0)
 if len(ds)<100:break
if '--allow-none' in sys.argv: print('NONE');raise SystemExit(0)
raise SystemExit('No successful active Pages deployment found (verify settings/status).')
