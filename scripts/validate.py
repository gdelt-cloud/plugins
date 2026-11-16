#!/usr/bin/env python3
"""
Structural validation for this marketplace, run in CI and before every push.

`claude plugin validate` checks a plugin against Anthropic's schema. This checks
cross-client invariants that schema cannot see, including failures that are silent at
runtime:

  1. A root `.mcp.json`. Claude Code and Codex BOTH auto-discover that filename, with
     incompatible schemas (`headers` + `${user_config.X}` vs `http_headers` +
     `bearer_token_env_var`, and Codex has no interpolation). Ship per-CLI files instead.
  2. A remote server declared without `"type": "http"`. Claude Code reads it as stdio,
     finds no command, and skips the server — no error, just no tools.
  3. A `${user_config.X}` used in a header but not marked `required: true`. When unset the
     placeholder passes through UNEXPANDED and the connection fails, rather than falling
     back to OAuth.
  4. `skills/` or `commands/` placed inside `.claude-plugin/` rather than at the plugin root.
  5. Claude, Codex, and Cursor marketplace sources, skill roots, skill sets, and version
     policy drifting apart.

Run: python3 scripts/validate.py
"""
import json, re, pathlib, sys, hashlib

RESERVED = {"claude-code-marketplace","claude-code-plugins","claude-plugins-official",
 "claude-plugins-community","claude-community","anthropic-marketplace","anthropic-plugins",
 "agent-skills","anthropic-agent-skills","knowledge-work-plugins","life-sciences",
 "claude-for-legal","claude-for-financial-services","financial-services-plugins",
 "first-party-plugins","healthcare"}
KEBAB = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
ROOT = pathlib.Path(__file__).resolve().parent.parent
errs = []
try:
    exec((ROOT / 'scripts/validate_workflows.py').read_text(), {'__file__': str(ROOT / 'scripts/validate_workflows.py')})
except Exception as error:
    errs.append(f'Workflow bundle failed validation: {error}')
EXPECTED_GDELT_SKILLS = {
    'building-with-the-api',
    'core-api',
    'counterparty-exposure',
    'country-risk-series',
    'getting-started',
    'hosted-monitors',
    'supplier-disruption',
    'war-risk-underwriting',
}

# ★ THE FREE TIER STOPPED READING THE API ON 2026-09-08, AND THIS README SAID OTHERWISE.
# "the free plan reads every dataset" was true when written and became a false promise the night
# the programmatic cutoff shipped. Plan terms changed twice more after that, and every restatement
# here went stale with them. So the plugins state NO plan terms: they link to the pricing page,
# which is generated from the monorepo's plan constants. The monorepo's
# tests/marketing/free-plan-copy.test.ts holds this repo to the same rule when it is checked out
# beside it.
FORBIDDEN_CLAIMS = [
    re.compile(r'free plan (can )?reads? every dataset', re.I),
    re.compile(r'including the free tier', re.I),
    re.compile(r'entity_match\s*=\s*(?:material|actor)', re.I),
    re.compile(r'entity_match[^\n]{0,80}defaults? to\s+`?material', re.I),
    re.compile(r'accepted values are\s+`?material', re.I),
]
PRICING_URL = 'https://gdeltcloud.com/pricing'
PRICING_LINK_FILES = ('README.md', 'plugins/gdelt-cloud/skills/getting-started/references/client-setup.md')
# A plan allowance restated in prose: a monthly QU amount, an evaluation or trial length, a one-time
# grant, a starter-call count. Prices of single API actions ("5 QU" for a shared Situation) are API
# contract, not plan terms, and stay allowed.
PLAN_TERM_RESTATEMENTS = [
    re.compile(r'\b\d[\d,]*\s*QU\s+(?:a|per)\s+month', re.I),
    re.compile(r'\b\d[\d,]*\s*QU\s+monthly', re.I),
    re.compile(r'\b\d+-day\s+(?:evaluation|trial|extension)', re.I),
    re.compile(r'\bone-time\s+\d[\d,]*\s*QU', re.I),
    re.compile(r'\b\d[\d,]*\s*QU\s+grant', re.I),
    re.compile(r'\b\d[\d,]*\s+starter\s+calls', re.I),
]
CLAIM_SCANNED_MANIFESTS = (
    '.claude-plugin/marketplace.json',
    '.agents/plugins/marketplace.json',
    '.cursor-plugin/marketplace.json',
)

# The frontmatter `description:` is the ONLY thing the model triggers on. A skill that answers
# Situations, country context, publication activity and office-holders but does not SAY so in
# that one line is never selected for those asks, however good its body is.
DESCRIPTION_KEYWORDS = {
    'core-api': ('Situation', 'Countr', 'activity', 'office'),
    'hosted-monitors': ('Situation', 'Countr', 'activity', 'office', 'query'),
    'getting-started': ('Situation', 'Countr', 'activity', 'office'),
}

# building-with-the-api carries the build-anything section (a section, not a ninth skill — a new
# skill would move EXPECTED_GDELT_SKILLS, the "eight skills" count and three manifests).
BUILD_ANYTHING_HEADINGS = (
    '## Build anything: first principles',
    '## Four worked builds',
    '### 1. A query Monitor',
    '### 2. A country brief',
    '### 3. A Situation tracker',
    '### 4. An entity dossier',
)


def frontmatter_description(text):
    parts = text.split('---')
    if len(parts) < 3:
        return ''
    for line in parts[1].splitlines():
        if line.startswith('description:'):
            return line[len('description:'):].strip()
    return ''


def check_customer_copy():
    scanned = [ROOT / 'README.md']
    scanned += [ROOT / m for m in CLAIM_SCANNED_MANIFESTS]
    for d in sorted((ROOT / 'plugins').iterdir()):
        if not d.is_dir():
            continue
        for client in ('.claude-plugin', '.codex-plugin', '.cursor-plugin'):
            scanned.append(d / client / 'plugin.json')
        scanned += sorted(d.glob('skills/**/*.md'))
    for f in scanned:
        if not f.exists():
            continue
        text = f.read_text()
        for pattern in FORBIDDEN_CLAIMS:
            m = pattern.search(text)
            if m:
                errs.append(f"{f.relative_to(ROOT)}: forbidden claim {m.group(0)!r} — the Free tier "
                            f"no longer reads the API after the evaluation")
    for rel in PRICING_LINK_FILES:
        f = ROOT / rel
        if not f.exists():
            errs.append(f"{rel}: missing, so nothing links readers to the plan terms")
            continue
        if PRICING_URL not in f.read_text():
            errs.append(f"{rel}: must link {PRICING_URL} for plan terms")
    for f in [ROOT / 'README.md', *sorted((ROOT / 'plugins').rglob('*.md'))]:
        text = f.read_text()
        for pattern in PLAN_TERM_RESTATEMENTS:
            m = pattern.search(text)
            if m:
                errs.append(f"{f.relative_to(ROOT)}: restates a plan term {m.group(0)!r} — link "
                            f"{PRICING_URL} instead")
    skills = ROOT / 'plugins' / 'gdelt-cloud' / 'skills'
    for skill, keywords in DESCRIPTION_KEYWORDS.items():
        f = skills / skill / 'SKILL.md'
        if not f.exists():
            continue
        desc = frontmatter_description(f.read_text())
        for kw in keywords:
            if kw not in desc:
                errs.append(f"{f.relative_to(ROOT)}: frontmatter description must mention {kw!r}")
    build = skills / 'building-with-the-api' / 'SKILL.md'
    if build.exists():
        text = build.read_text() + ''.join(p.read_text() for p in build.parent.glob('references/*.md'))
        for heading in BUILD_ANYTHING_HEADINGS:
            if heading not in text:
                errs.append(f"{build.relative_to(ROOT)}: missing heading {heading!r}")


def load(p):
    try:
        return json.loads((ROOT / p).read_text())
    except Exception as e:
        errs.append(f"{p}: {e}")
        return None


def main() -> int:
    client_sources = {'claude': {}, 'codex': {}, 'cursor': {}}
    mkt = load('.claude-plugin/marketplace.json')
    if mkt:
        for k in ('name', 'owner', 'plugins'):
            if k not in mkt:
                errs.append(f"marketplace.json missing required '{k}'")
        if mkt.get('name') in RESERVED:
            errs.append(f"marketplace name '{mkt['name']}' is reserved for Anthropic")
        if not KEBAB.match(mkt.get('name', '')):
            errs.append(f"marketplace name '{mkt.get('name')}' is not kebab-case")
        root = (mkt.get('metadata') or {}).get('pluginRoot', '.')
        for entry in mkt.get('plugins', []):
            for k in ('name', 'source'):
                if k not in entry:
                    errs.append(f"plugin entry missing '{k}': {entry}")
            if not KEBAB.match(entry.get('name', '')):
                errs.append(f"plugin name '{entry.get('name')}' is not kebab-case")
            if isinstance(entry.get('source'), str) and not (ROOT / root / entry['source']).is_dir():
                errs.append(f"source does not resolve: {root}/{entry['source']}")
            elif isinstance(entry.get('source'), str):
                client_sources['claude'][entry['name']] = (ROOT / root / entry['source']).resolve()

    for d in sorted((ROOT / 'plugins').iterdir()):
        if not d.is_dir():
            continue
        rel = d.relative_to(ROOT)
        if (d / '.mcp.json').exists():
            errs.append(f"{rel}/.mcp.json — both CLIs auto-discover this name with incompatible "
                        f"schemas; use .mcp.claude.json and .mcp.codex.json")
        for bad in ('skills', 'commands', 'agents', 'hooks'):
            if (d / '.claude-plugin' / bad).exists():
                errs.append(f"{rel}/.claude-plugin/{bad} — must sit at the plugin root")

        man = load(rel / '.claude-plugin' / 'plugin.json')
        if not man:
            continue
        if 'name' not in man:
            errs.append(f"{rel}: plugin.json missing 'name'")
        mcp_rel = man.get('mcpServers')
        if mcp_rel:
            mcp = load(rel / mcp_rel)
            if mcp:
                servers = mcp.get('mcpServers', {})
                if not servers:
                    errs.append(f"{rel}/{mcp_rel}: no mcpServers declared")
                for name, cfg in servers.items():
                    if 'url' in cfg and cfg.get('type') != 'http':
                        errs.append(f"{rel} server '{name}': remote url without \"type\": \"http\" "
                                    f"— Claude Code reads it as stdio and skips it")
                declared = man.get('userConfig') or {}
                for u in set(re.findall(r'\$\{user_config\.([A-Za-z0-9_]+)\}', json.dumps(mcp))):
                    if u not in declared:
                        errs.append(f"{rel}: ${{user_config.{u}}} is not declared in userConfig")
                    elif not declared[u].get('required'):
                        errs.append(f"{rel}: userConfig '{u}' is interpolated into a header but is "
                                    f"not required:true — unset, it passes through unexpanded and "
                                    f"the connection fails instead of falling back to OAuth")
        for s in sorted((d / 'skills').iterdir()) if (d / 'skills').is_dir() else []:
            f = s / 'SKILL.md'
            if not f.exists():
                errs.append(f"{s.relative_to(ROOT)}: no SKILL.md")
                continue
            head = f.read_text()[:800]
            if not head.startswith('---'):
                errs.append(f"{f.relative_to(ROOT)}: no YAML frontmatter")
            elif 'description:' not in head.split('---')[1]:
                errs.append(f"{f.relative_to(ROOT)}: frontmatter carries no description, so the "
                            f"model has nothing to trigger on")

    cx = load('.agents/plugins/marketplace.json')
    if cx:
        for entry in cx.get('plugins', []):
            p = pathlib.Path(entry['source']['path'])
            client_sources['codex'][entry['name']] = (ROOT / p).resolve()
            if not (ROOT / p).is_dir():
                errs.append(f"codex source does not resolve: {p}")
            elif not (ROOT / p / '.codex-plugin' / 'plugin.json').exists():
                errs.append(f"{p}: no .codex-plugin/plugin.json")
            # ★ THE POLICY ENUMS ARE CLOSED, AND A BAD VALUE KILLS THE WHOLE MARKETPLACE. Not the
            # one entry — `codex plugin marketplace add` refuses to parse the FILE:
            #   unknown variant `NONE`, expected `ON_INSTALL` or `ON_USE`
            # so one wrong string on the docs plugin made both plugins uninstallable. "NONE" is not
            # a quieter way of saying no auth; the encoding for no auth is the ABSENCE of the key.
            pol = entry.get('policy', {})
            auth = pol.get('authentication')
            if auth is not None and auth not in ('ON_INSTALL', 'ON_USE'):
                errs.append(f"{p}: policy.authentication={auth!r} — only ON_INSTALL or ON_USE are "
                            f"valid; omit the key entirely for a server that needs no auth")
            inst = pol.get('installation')
            if inst is not None and inst not in ('AVAILABLE', 'INSTALLED_BY_DEFAULT', 'NOT_AVAILABLE'):
                errs.append(f"{p}: policy.installation={inst!r} is not a value codex accepts")

    # ★ CURSOR IS THE THIRD CLIENT AND WAS INVISIBLE HERE. Adding `.cursor-plugin/` without adding
    # it to this loop left the validator reporting "0 errors" while never opening the new files —
    # a green that means "not checked", which is worse than a red. Same shape as the two above.
    cur = load('.cursor-plugin/marketplace.json')
    if cur:
        for entry in cur.get('plugins', []):
            p = pathlib.Path(entry['source'])
            client_sources['cursor'][entry['name']] = (ROOT / p).resolve()
            if not (ROOT / p).is_dir():
                errs.append(f"cursor source does not resolve: {p}")
                continue
            man = load(p / '.cursor-plugin' / 'plugin.json')
            if not man:
                errs.append(f"{p}: no .cursor-plugin/plugin.json")
                continue
            if man.get('name') != entry['name']:
                errs.append(f"{p}: cursor manifest name {man.get('name')!r} != marketplace {entry['name']!r}")
            # `mcpServers` may be a path; when it is, the file has to exist or the servers are silent.
            mcp = man.get('mcpServers')
            if isinstance(mcp, str) and not (ROOT / p / mcp).exists():
                errs.append(f"{p}: cursor mcpServers points at {mcp}, which does not exist")
            # Skills are the same SKILL.md convention as the other two clients — so a manifest that
            # claims them while the directory is absent ships a plugin that triggers on nothing.
            sk = man.get('skills')
            if isinstance(sk, str) and not (ROOT / p / sk).is_dir():
                errs.append(f"{p}: cursor skills points at {sk}, which is not a directory")

    # All three marketplaces publish the same products. A source drift here is especially hard to
    # see: each client validates its own manifest while users receive different plugin contents.
    source_name_sets = {client: set(sources) for client, sources in client_sources.items()}
    if len({frozenset(names) for names in source_name_sets.values()}) != 1:
        errs.append(f"marketplace plugin sets differ across clients: {source_name_sets}")

    for plugin_name in sorted(set().union(*source_name_sets.values())):
        resolved_sources = {
            client: sources.get(plugin_name)
            for client, sources in client_sources.items()
            if sources.get(plugin_name) is not None
        }
        if len(set(resolved_sources.values())) != 1:
            display = {client: str(path) for client, path in resolved_sources.items()}
            errs.append(f"{plugin_name}: marketplace sources differ across clients: {display}")
            continue
        if len(resolved_sources) != 3:
            continue

        plugin_root = next(iter(resolved_sources.values()))
        rel = plugin_root.relative_to(ROOT)
        manifests = {
            'claude': load(rel / '.claude-plugin' / 'plugin.json'),
            'codex': load(rel / '.codex-plugin' / 'plugin.json'),
            'cursor': load(rel / '.cursor-plugin' / 'plugin.json'),
        }
        if not all(manifests.values()):
            continue

        # Codex plugin JSON uses mcpServers; mcp_servers is the TOML configuration
        # spelling and silently yields zero native plugin servers.
        codex_mcp_path = manifests['codex'].get('mcpServers')
        if not isinstance(codex_mcp_path, str):
            errs.append(f"{rel}: Codex mcpServers must name a packaged JSON file")
        else:
            codex_mcp = load(rel / codex_mcp_path)
            servers = codex_mcp.get('mcpServers') if codex_mcp else None
            if not isinstance(servers, dict) or not servers:
                errs.append(f"{rel}/{codex_mcp_path}: Codex plugin JSON requires nonempty mcpServers")

        # Claude is deliberately unversioned so skill-only fixes are not pinned in its cache.
        if 'version' in manifests['claude']:
            errs.append(f"{plugin_name}: Claude manifest must remain unversioned")
        codex_version = manifests['codex'].get('version')
        cursor_version = manifests['cursor'].get('version')
        if not codex_version or not cursor_version:
            errs.append(f"{plugin_name}: Codex and Cursor manifests both require a version")
        elif codex_version != cursor_version:
            errs.append(
                f"{plugin_name}: Codex version {codex_version!r} != Cursor version {cursor_version!r}"
            )

        skill_refs = {
            client: manifest.get('skills')
            for client, manifest in manifests.items()
            if manifest.get('skills') is not None
        }
        if not skill_refs:
            continue
        if set(skill_refs) != {'claude', 'codex', 'cursor'}:
            errs.append(f"{plugin_name}: skills must be declared by all three clients: {skill_refs}")
            continue
        skill_dirs = {
            client: (plugin_root / pathlib.Path(ref)).resolve()
            for client, ref in skill_refs.items()
            if isinstance(ref, str)
        }
        if len(skill_dirs) != 3 or len(set(skill_dirs.values())) != 1:
            display = {client: str(path) for client, path in skill_dirs.items()}
            errs.append(f"{plugin_name}: skill directories differ across clients: {display}")
            continue
        skill_dir = next(iter(skill_dirs.values()))
        actual_skills = {
            path.name for path in skill_dir.iterdir()
            if path.is_dir() and (path / 'SKILL.md').exists()
        }
        for skill_file in skill_dir.glob('*/SKILL.md'):
            text = skill_file.read_text()
            if skill_file.parent.name == 'hosted-monitors' and 'window_days' in text:
                errs.append(f"{skill_file.relative_to(ROOT)}: query Monitors must use checkpoint intervals, not retired rolling configuration")
            if 'collapse_duplicates' in text:
                errs.append(
                    f"{skill_file.relative_to(ROOT)}: retired collapse_duplicates parameter must not be taught"
                )
        if plugin_name == 'gdelt-cloud' and actual_skills != EXPECTED_GDELT_SKILLS:
            errs.append(
                f"{plugin_name}: shared skill set drifted; missing="
                f"{sorted(EXPECTED_GDELT_SKILLS - actual_skills)}, extra="
                f"{sorted(actual_skills - EXPECTED_GDELT_SKILLS)}"
            )

    # Skills must remain usable after installation, without the source checkout.
    for plugin_root in (ROOT / 'plugins').iterdir():
        if not plugin_root.is_dir():
            continue
        for doc in plugin_root.glob('skills/**/*.md'):
            for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', doc.read_text()):
                if '://' in target or target.startswith('#'):
                    continue
                dest = (doc.parent / target.split('#')[0]).resolve()
                if not dest.is_relative_to(plugin_root.resolve()) or not dest.is_file():
                    errs.append(f"{doc.relative_to(ROOT)}: missing or escaping packaged reference {target}")

    check_customer_copy()

    for e in errs:
        print(f"ERROR: {e}")
    print(f"\n{len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
