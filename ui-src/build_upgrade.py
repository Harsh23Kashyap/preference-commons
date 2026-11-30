"""Package a retrospective review desk without rebuilding scientific outputs."""
from pathlib import Path
import base64,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[1]; S=R/'site-v2'
if S.exists(): shutil.rmtree(S)
S.mkdir()
for name in subprocess.check_output(['git','ls-files','-z','website'],cwd=R).decode().split('\0'):
 if not name: continue
 source=R/name; relative=source.relative_to(R/'website'); target=S/'original'/relative
 target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
 if relative.parts[0]=='fonts':
  target=S/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
raw=(R/'website/data.json').read_bytes();(S/'data.json').write_bytes(raw)
sha=hashlib.sha256(raw).hexdigest()
css=(R/'website/styles.css').read_text()+'''\n.wrap{max-width:1120px}.hero{display:block;padding:36px 0 28px}.hero h1{font-size:calc(clamp(36px,4vw,54px)*var(--font-scale));max-width:850px;margin-bottom:14px}.hero .lead{max-width:75ch;font-size:calc(17px*var(--font-scale))}.eyebrow{margin-bottom:14px}.section{padding:30px 0}.criteria{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}.criteria label{display:block}.criteria input{display:block;width:100%;margin-top:7px}.review-actions{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}.review-row{padding:20px 0;border-top:1px solid var(--line)}.review-row h3{font-size:calc(21px*var(--font-scale));margin-bottom:9px}.review-row p{margin:6px 0}.checks{display:flex;gap:12px;flex-wrap:wrap;color:var(--muted)}.pass{color:var(--mint)}.fail{color:var(--rose)}.review-row small{display:block;color:var(--muted)}textarea{width:100%;background:var(--panel);color:var(--ink);font:inherit;border:1px solid var(--line);padding:12px;min-height:100px}#review-message{min-height:28px}.footer{padding-bottom:100px} @media(max-width:760px){.hero{padding:24px 0}.criteria{grid-template-columns:1fr}.topbar nav{gap:16px}}\n'''
integrity='sha256-'+base64.b64encode(hashlib.sha256((R/'ui-src/review.mjs').read_bytes()).digest()).decode()
html=(R/'ui-src/template.html').read_text().replace('REVIEW_INTEGRITY',integrity).replace('<!--CSS-->',css).replace('<!--EDITOR-->',(R/'website/editor.html').read_text()).replace('EVIDENCE_SHA',sha)
(S/'index.html').write_text(html)
shutil.copy(R/'ui-src/review.mjs',S/'review.mjs');shutil.copy(R/'website/favicon.svg',S/'favicon.svg')
print('Built review desk; evidence SHA256',sha)
