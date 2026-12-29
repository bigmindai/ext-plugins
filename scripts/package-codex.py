"""Build the Codex review ZIP without private notes or other hosts' configs."""
import json
from pathlib import Path
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
plugin = root / 'plugins/bigmind'
for check in ['validate-plugin.py', 'validate-isolated-skills.py']:
    subprocess.run([sys.executable, root / 'scripts' / check], check=True, cwd=root)
manifest = '.codex-plugin/plugin.json'
data = json.loads((plugin / manifest).read_text())
config = plugin / data['mcpServers']
data['mcpServers'] = './.mcp.json'
output = root / 'review/openai' / f"{data['name']}-{data['version']}.zip"
output.parent.mkdir(parents=True, exist_ok=True)
files = subprocess.check_output(['git', 'ls-files', 'skills'], cwd=plugin, text=True).splitlines()
with zipfile.ZipFile(output.with_suffix('.tmp'), 'w', zipfile.ZIP_DEFLATED) as archive:
    archive.writestr(manifest, json.dumps(data, ensure_ascii=False, indent=2))
    archive.writestr('.mcp.json', config.read_bytes().strip())
    for name in ['assets/icon.png', *files]:
        path = plugin / name
        if path.is_symlink() or not path.resolve().is_relative_to(plugin) or path.suffix not in {'.png', '.md'}:
            raise ValueError(f'Unexpected file {name}')
        archive.write(path, name)
    archive.write(root / 'LICENSE', 'LICENSE')
with zipfile.ZipFile(output.with_suffix('.tmp')) as check:
    if check.testzip() is not None:
        raise ValueError('Corrupt package')
    if output.exists():
        with zipfile.ZipFile(output) as prior:
            if set(prior.namelist()) != set(check.namelist()) or any(prior.read(n) != check.read(n) for n in check.namelist()):
                raise ValueError('Package contents changed. Bump the version first.')
if output.exists():
    output.with_suffix('.tmp').unlink()
else:
    output.with_suffix('.tmp').rename(output)
print(output)
