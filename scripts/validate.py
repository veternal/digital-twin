#!/usr/bin/env python3
"""Read-only package and live-source checks. No install, copy, mutation or network."""
import argparse, hashlib, json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def hashfile(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def emit(obj): print(json.dumps(obj,ensure_ascii=True,indent=2))
def package():
    manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
    config=json.loads((ROOT/'config/sources.json').read_text(encoding='utf-8'))
    errors=[]
    actual={f.relative_to(ROOT).as_posix() for f in ROOT.rglob('*') if f.is_file() and f.name!='manifest.json' and '__pycache__' not in f.parts}
    expected=set(manifest['files'])
    for x in sorted(actual^expected): errors.append('missing_or_unlisted:'+x)
    for x,h in manifest['files'].items():
        f=ROOT/x
        if f.is_file() and hashfile(f)!=h: errors.append('hash_mismatch:'+x)
    for e in config['sources']:
        f=ROOT/e['snapshot_path']
        if not f.is_file() or hashfile(f)!=e['snapshot_sha256']: errors.append('snapshot_mismatch:'+e['id'])
    emit({'mode':'package','status':'FAIL' if errors else 'PASS','checked_files':len(expected),'snapshots':len(config['sources']),'errors':errors,'limitation':'Byte integrity only; not current authority or runtime acceptance.'})
    return bool(errors)
def live(cfg):
    data=json.loads(cfg.read_text(encoding='utf-8-sig')); results=[]; errors=[]; warnings=[]; content={}
    for e in data['sources']:
        f=Path(e['source_path']); item={'id':e['id'],'path':str(f)}
        try:
            b=f.read_bytes(); h=hashlib.sha256(b).hexdigest(); content[e['id']]=b.decode('utf-8-sig'); item.update(sha256=h,bytes=len(b),snapshot_match=h==e['snapshot_sha256'])
            if 'previously_reported_live_sha256' in e and h!=e['previously_reported_live_sha256']: warnings.append('historical_live_hash_changed:'+e['id'])
            if 'reported_prefix' in e and not h.startswith(e['reported_prefix']): warnings.append('historical_method_hash_changed:'+e['id'])
        except (OSError,UnicodeError) as ex: item['error']=str(ex); errors.append('unreadable:'+e['id'])
        results.append(item)
    rules=content.get('rules',''); plan=content.get('plan',''); rule_date=None; scheme=None
    if rules and plan:
        # Only parse version table after section 7; manual semantic/identity check still required.
        section=re.search(r'^##\s*7[.、]\s*版本记录\s*$',rules,re.M)
        rows=re.findall(r'^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(V\d+(?:\.\d+)+)\s*\|',rules[section.end():] if section else '',re.M)
        if rows: rule_date,scheme=rows[-1]
        else: errors.append('rule_version_record_missing')
        title=re.search(r'^#\s*数字分身落地方案\s+(V\d+(?:\.\d+)+)\s*$',plan,re.M)
        if not title or scheme!=title.group(1) or scheme!=data['expected_scheme']: errors.append('scheme_version_mismatch_or_unrecognized')
        if rule_date and rule_date<data['last_reported_rule_date']: errors.append('rule_older_than_last_reported')
        if rule_date and rule_date>data['last_reported_rule_date']: warnings.append('rule_date_newer_than_previous_report_verify_change')
    task=Path(data['task_root']);
    if not task.is_dir(): errors.append('task_root_unavailable')
    emit({'mode':'live','status':'FAIL' if errors else 'REQUIRES_MANUAL_REVIEW','rule_date':rule_date,'scheme':scheme,'task_root':str(task),'sources':results,'errors':errors,'warnings':warnings,'limitation':'Readability and structural checks only. Agent must read live text, verify authority and references, and obtain applicable approvals. No historical fallback.'})
    return bool(errors)
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--mode',choices=['package','live'],default='package'); a.add_argument('--config',type=Path,default=ROOT/'config/sources.json'); args=a.parse_args()
    try: sys.exit(int(live(args.config) if args.mode=='live' else package()))
    except (OSError,ValueError,KeyError) as exc: emit({'status':'FAIL','error':str(exc)}); sys.exit(1)
