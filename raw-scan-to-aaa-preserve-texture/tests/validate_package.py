from pathlib import Path
import ast, json, re, sys

root=Path(__file__).resolve().parents[1]
errors=[]

def fail(msg): errors.append(msg)

required=[
 'SKILL.md','README.md','ATTRIBUTION.md','LICENSE','PACKAGE_MANIFEST.json',
 'references/texture-preservation-contract.md','references/defect-classification.md','references/workflow.md','references/sculpting-recipes.md','references/visual-qa.md','references/failure-patterns.md','references/vehicle-qa.md','references/game-delivery.md','references/mcp-execution.md','references/completion-gates.md',
 'scripts/scan_audit.py','scripts/texture_binding_check.py','scripts/surface_displacement_report.py','tests/acceptance-scenarios.md','tests/validate_package.py'
]
for rel in required:
    if not (root/rel).is_file(): fail(f'missing file: {rel}')

skill=(root/'SKILL.md').read_text(encoding='utf-8') if (root/'SKILL.md').exists() else ''
if not skill.startswith('---\n'): fail('SKILL.md missing YAML frontmatter')
if 'name: raw-scan-to-aaa-preserve-texture' not in skill: fail('unexpected skill name')
if not re.search(r'^description:\s*["\']?Use when', skill, re.M): fail("description must begin with 'Use when'")
for phrase in ['original scan texture','UV coordinates','rollback','free-orbit','re-read scene state','no unrelated edits, saves, renders, or exports','per-face material indices','capture_preservation_baseline']:
    if phrase.lower() not in skill.lower(): fail(f'SKILL.md missing required behavior: {phrase}')

# No ChatGPT install-card metadata in the portable ZIP.
for rel in ['agents/openai.yaml','assets/icon.svg']:
    if (root/rel).exists(): fail(f'portable archive must not include install-card metadata: {rel}')

manifest=json.loads((root/'PACKAGE_MANIFEST.json').read_text(encoding='utf-8')) if (root/'PACKAGE_MANIFEST.json').exists() else {'files':[]}
actual=sorted(str(p.relative_to(root)).replace('\\','/') for p in root.rglob('*') if p.is_file() and '__pycache__' not in str(p))
listed=sorted(manifest.get('files',[]))
if actual != listed:
    for x in sorted(set(actual)-set(listed)): fail(f'manifest missing file: {x}')
    for x in sorted(set(listed)-set(actual)): fail(f'manifest lists absent file: {x}')

# Parse every Python file without producing __pycache__.
for py in root.rglob('*.py'):
    try: ast.parse(py.read_text(encoding='utf-8'), filename=str(py))
    except SyntaxError as e: fail(f'python syntax error {py.relative_to(root)}: {e}')

# Audit utilities must remain read-only by contract.
for rel in ['scripts/scan_audit.py','scripts/texture_binding_check.py','scripts/surface_displacement_report.py']:
    p=root/rel
    if not p.exists(): continue
    txt=p.read_text(encoding='utf-8')
    for forbidden in ['bpy.ops.wm.save','bpy.ops.export','bpy.data.objects.remove','bpy.data.meshes.remove','bpy.ops.object.delete','bpy.ops.mesh.delete']:
        if forbidden in txt: fail(f'read-only utility contains forbidden write operation {forbidden}: {rel}')

contract=(root/'references/texture-preservation-contract.md').read_text(encoding='utf-8').lower() if (root/'references/texture-preservation-contract.md').exists() else ''
for phrase in ['replace the original scan image','flat body-color material','voxel-remesh','same original image']:
    if phrase not in contract: fail(f'preservation contract missing: {phrase}')

if errors:
    print('FAIL')
    for e in errors: print('-',e)
    sys.exit(1)
print('PASS: portable package structure, preservation contract, manifest, Python syntax, and read-only audit utilities validated')
