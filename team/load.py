"""Print the --agents JSON for one team agent: python3 -I team/load.py NAME"""
import json, os, sys
name = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(here, name + '.md')).read()
meta, body = {}, text
if text.startswith('---\n'):
    head, body = text[4:].split('\n---\n', 1)
    for line in head.splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
agent = {'description': meta.get('description', name), 'prompt': body.strip()}
if meta.get('tools'):
    agent['tools'] = [t.strip() for t in meta['tools'].split(',') if t.strip()]
if meta.get('model'):
    agent['model'] = meta['model']
print(json.dumps({name: agent}))
