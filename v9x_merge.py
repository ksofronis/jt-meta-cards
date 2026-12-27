"""Merge the parts of a bulk video rollout into v9x_manifest.json (usage: v9x_merge.py PART.json ...).
Old files are listed in v9x_old.json and removed only after the new feed is pushed (--drop)."""
import sys, os, json, glob
if '--drop' in sys.argv:
    import boto3
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'], aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')
    used = {f for e in json.load(open('v9x_manifest.json')).values() for f in e['files'].values()}
    for f in json.load(open(sys.argv[2])):
        if f not in used: s3.delete_object(Bucket=os.environ['R2_BUCKET'], Key=f)
    sys.exit()
man = json.load(open('v9x_manifest.json')); old = []; n = 0
for p in sys.argv[1:]:
    for i, e in json.load(open(p)).items():
        if man.get(i, {}).get('key') == e['key']: continue  # the hourly run already made it
        old += [f for f in man.get(i, {}).get('files', {}).values() if f not in e['files'].values()]
        man[i] = e; n += 1
json.dump(man, open('v9x_manifest.json', 'w'), ensure_ascii=False, indent=0)
json.dump(old, open('/tmp/v9x_old.json', 'w')); print('merged', n, 'old files', len(old))
