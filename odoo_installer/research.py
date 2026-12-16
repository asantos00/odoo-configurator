"""Offline navigator for versioned Odoo documentation, source and connector research."""

import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlparse

from .spec import VERSIONS, PlanError

INDEX = Path(__file__).with_name('research_index.json')
HOSTING = ('online', 'sh', 'self-hosted')
AUTHORITIES = {
    'official-docs': 'Check version, exact steps and limitations; run the representative flow.',
    'odoo-source': 'Inspect the matching major, manifest, selected code and tests. Enterprise access may require a license.',
    'industry-example': 'Use as implementation precedent, not as evidence of standard behavior or edition support.',
    'marketplace': 'Discovery only. Confirm technical name, major, license, dependencies and vendor support.',
    'community-source': 'Discovery and source review. A repository or branch does not establish that one addon migrated.',
    'provider-docs': 'Verify contract, test tenant, version, granted operations and behavior on errors.',
}
ALLOWED = {'www.odoo.com', 'apps.odoo.com', 'github.com', 'api-docs.toconline.pt',
           'devdocs.prestashop-project.org', 'ecosystem.ventor.tech', 'www.dpd.com'}


def terms(text):
    normalized = unicodedata.normalize('NFKD', text.casefold())
    return ' '.join(re.findall(r'[a-z0-9]+', ''.join(c for c in normalized if not unicodedata.combining(c))))


def read_index():
    return json.loads(INDEX.read_text(encoding='utf-8'))


def source(row, major):
    url = row['url'].replace('{major}', str(major))
    location = urlparse(url)
    if (location.scheme != 'https' or location.netloc not in ALLOWED or '{' in url
            or row['authority'] not in AUTHORITIES):
        raise PlanError(f'Unsupported research source: {row["title"]}')
    return {'title': row['title'], 'authority': row['authority'], 'url': url}


def amount(query, keys):
    # Match complete normalized words or phrases. "kit" must not match "Shopify toolkit".
    return sum(len(phrase.split()) ** 2 for phrase in {terms(raw) for raw in keys}
               if phrase and f' {phrase} ' in f' {query} ')


def locate(topic, major, hosting):
    if type(major) is not int or major not in VERSIONS or hosting not in HOSTING:
        raise PlanError('Research requires a supported Odoo major and explicit hosting')
    if not isinstance(topic, str) or not topic.strip() or len(topic) > 400:
        raise PlanError('Use a short, generic research topic (1–400 characters)')
    index = read_index()
    query = terms(topic)
    ranked = sorted(((amount(query, lane['match']), lane) for lane in index['routes']),
                    key=lambda result: (-result[0], result[1]['id']))
    routes = [{'id': row['id'], 'question': row['question'], 'verify': row['verify'],
               'sources': [source(ref, major) for ref in row['sources']]}
              for score, row in ranked[:3] if score > 0]
    limits = ['Source directions only; no URLs were fetched, no connector was qualified, and no system changed.']
    if hosting == 'online':
        limits.append('Odoo Online cannot install third-party code addons. Addon sources are for research or alternative hosting only.')
    else:
        limits.append('Test addon compatibility on the exact edition, licensed dependency set, major and deployment.')
    return {'major': major, 'hosting': hosting, 'status': 'routes_found' if routes else 'no_index_match',
            'routes': routes, 'start_here': [source(ref, major) for ref in index['directory']],
            'source_authorities': AUTHORITIES, 'limits': limits}
