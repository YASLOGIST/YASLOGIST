"""Generate a self-contained card from anonymous, public GitHub API data."""
import datetime
import html
import json
import pathlib
import urllib.request

LOGIN = 'YASLOGIST'
ROOT = pathlib.Path(__file__).resolve().parent.parent

def get(path):
    req = urllib.request.Request('https://api.github.com' + path, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'YAS-public-profile', 'X-GitHub-Api-Version': '2022-11-28'})
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)

def collect():
    user = get('/users/' + LOGIN)
    repos = {}
    for page in range(1, 101):
        batch = get(f'/users/{LOGIN}/repos?type=owner&per_page=100&page={page}')
        if not isinstance(batch, list):
            raise ValueError('Unexpected repository response')
        for repo in batch:
            if repo.get('private') is False and repo.get('visibility', 'public') == 'public' and repo.get('owner', {}).get('login', '').casefold() == LOGIN.casefold():
                repos[repo['id']] = repo
        if len(batch) < 100:
            break
    else:
        raise RuntimeError('Pagination limit reached')
    if len(repos) != user['public_repos']:
        raise ValueError('Public repository count mismatch')
    metrics = [('PUBLIC REPOSITORIES', len(repos)), ('STARS', sum(r['stargazers_count'] for r in repos.values())), ('FORKS', sum(r['forks_count'] for r in repos.values())), ('FOLLOWERS', user['followers'])]
    if any(type(n) is not int or n < 0 for _, n in metrics):
        raise ValueError('Invalid metric')
    return metrics

def render(metrics, date):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 258" role="img" aria-label="Verified public GitHub statistics"><rect width="840" height="258" rx="10" fill="#070c12"/><rect x="1" y="1" width="838" height="256" rx="10" fill="none" stroke="#29445d"/><path d="M22 15H84M756 243H818" fill="none" stroke="#248fff" stroke-width="2"/>', f'<text x="24" y="34" font-family="monospace" font-size="14" fill="#9bb1c7">PUBLIC SIGNAL / {html.escape(str(date))} UTC</text>', '<path d="M24 47H816M420 59V239M24 148H816" stroke="#263746" fill="none"/>']
    for i, (label, n) in enumerate(metrics):
        x = 36 + (i % 2) * 410
        y = 79 + (i // 2) * 96
        parts.append(f'<text x="{x}" y="{y}" font-family="monospace" font-size="18" fill="#56b0ff">{html.escape(label)}</text><text x="{x}" y="{y+45}" font-family="monospace" font-size="38" font-weight="bold" fill="#eef4fa">{n:,}</text>')
    return ''.join(parts) + '</svg>'

def main():
    metrics = collect()
    svg = render(metrics, datetime.datetime.now(datetime.timezone.utc).date())
    dest = ROOT / 'assets/readme/public-stats.svg'
    tmp = dest.with_suffix('.tmp')
    tmp.write_text(svg, encoding='utf-8')
    tmp.replace(dest)
    print('Public-only metrics verified:', dict(metrics))

if __name__ == '__main__':
    main()
