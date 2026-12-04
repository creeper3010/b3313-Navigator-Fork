import networkx as nx
import pylab
import sys 
try:
    import regex as re
except:
    import re

from bs4 import BeautifulSoup
from pathlib import Path
import requests
import random
import pickle
import dijkstar
import time
import json

def parse_version_tag(name):
    m = re.search(r'\s*\(([^)]+)\)\s*$', name)
    if m:
        return m.group(1).strip()
    return None


VERSION_TUPLE = {
    "ua": (1, 0, 1),
    "a2ae": (1, 0, 2),
    "1.0.2": (1, 0, 2),
    "1.0": (1, 0, 0),
    "0.9": (0, 9, 0),
    "0.7": (0, 7, 0),
    "0.6.3": (0, 6, 3),
    "0.4": (0, 4, 0),
}
UA_BASED = {"ua", "a2ae"}
LEGACY_VERSIONS = {"1.0", "0.9", "0.7", "0.6.3", "0.4", "all"}

VERSION_PAGES = {
    "1.0.2": "B3313_v1.0.2",
    "1.0.1": "B3313_v1.0.1",
    "1.0": "B3313_v1.0",
    "0.9": "B3313_v0.9",
    "0.7": "B3313_v0.7",
    "0.6.3": "B3313_v0.6.3",
    "0.4": "B3313_v0.4",
    "a2ae": "Unabandoned_A2_Anniversary_Edition",
}

NON_AREA_TITLES = {
    'Unabandoned', 'Unabandoned A2 Anniversary Edition', 'List of Versions',
    'About W3313', 'Disclaimers', 'B13', 'E3313', 'real bee v1.0',
}


def _is_area_title(t):
    if t.startswith('B3313 ') or t.startswith('The B3313') or t.startswith('Developer Build'):
        return False
    if 'Build' in t or 'Era' in t:
        return False
    if t in NON_AREA_TITLES:
        return False
    return True


def fetch_version_areas(cache="version_areas.json"):
    data = {}
    if Path(cache).is_file():
        with open(cache, 'r', encoding='utf-8') as f:
            data = json.load(f)
    todo = [v for v in VERSION_PAGES if v not in data]
    if todo:
        with requests.Session() as sess:
            sess.headers.update({'User-Agent': 'B3313 Navigator/1.0'})
            for v in todo:
                r = sess.get(f"https://wiki.b3313.org/wiki/{VERSION_PAGES[v]}")
                if r.status_code != 200:
                    continue
                soup = BeautifulSoup(r.content, 'html.parser')
                div = soup.find('div', class_='mw-parser-output')
                names = set()
                if div:
                    for h in div.find_all(['h2', 'h3']):
                        if h.get_text(' ', strip=True) in ('Existing areas', 'Area List', 'Accessible areas'):
                            for el in h.find_all_next():
                                if el.name in ('h2', 'h3'):
                                    break
                                if el.name == 'a' and str(el.get('href', '')).startswith('/wiki/'):
                                    t = (el.get('title') or el.get_text(' ', strip=True)).replace('_', ' ').strip()
                                    if t and ':' not in t and _is_area_title(t):
                                        names.add(t)
                data[v] = sorted(names)
                label = 'A2AE (UA)' if v == 'a2ae' else v
                print(f"Fetched page {VERSION_PAGES[v]} ({label}): {len(names)} raw areas")
        with open(cache, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
    sets = {v: set(names) for v, names in data.items()}
    if '1.0' in sets:
        sets['1.0.2'] |= sets.get('1.0.1', set()) | sets['1.0']
        sets['1.0.1'] |= sets['1.0']
    return sets


def split_qualifier(name):
    m = re.match(r'^\(([^()]*?)\)\s*(.*)$', name)
    if not m:
        m = re.match(r'^([^()]*?)\)\s*(.*)$', name)
    if not m:
        return None, name.strip()
    return m.group(1).strip(), m.group(2).strip()


def _parse_version_tuple(s):
    parts = [p for p in re.split(r'[.-]', s) if p.isdigit()]
    t = tuple(int(p) for p in parts)
    while len(t) < 3:
        t += (0,)
    return t


def qualifier_matches(q, version):
    if version == "all" or not q:
        return True
    sel = VERSION_TUPLE[version]
    ql = q.lower().replace('–', '-')

    tokens = re.split(r'[^a-z0-9.]+', ql)
    if 'a2ae' in tokens:
        if version == "a2ae":
            return True
    ua_hit = 'ua' in tokens or 'unabandoned' in ql
    if ua_hit:
        if version in UA_BASED:
            return True
        if 'earlier' in ql:
            return True

    ok = False
    used_spans = []
    version_token = r'\d+(?:\.\d+)+'

    for m in re.finditer(r'v?(%s)\s*(?:-|to)\s*v?(%s)' % (version_token, version_token), ql):
        a, b = _parse_version_tuple(m.group(1)), _parse_version_tuple(m.group(2))
        ok |= a <= sel <= b
        used_spans.append(m.span())

    for m in re.finditer(r'v?(%s)\s*(?:\+|onwards|and later|later)' % version_token, ql):
        ok |= sel >= _parse_version_tuple(m.group(1))
        used_spans.append(m.span())

    for m in re.finditer(r'>=\s*v?(%s)' % version_token, ql):
        ok |= sel >= _parse_version_tuple(m.group(1))
        used_spans.append(m.span())

    for m in re.finditer(r'(?:<|pre[-\s]?|prior to)\s*v?(%s)' % version_token, ql):
        ok |= sel < _parse_version_tuple(m.group(1))
        used_spans.append(m.span())

    for m in re.finditer(r'(?<![\d.>])v?(%s)(?![\d.+-])' % version_token, ql):
        if any(m.start() >= s and m.end() <= e for s, e in used_spans):
            continue
        ok |= _parse_version_tuple(m.group(1)) == sel

    if not used_spans:
        return True
    return ok


def page_matches(attrs, version):
    if version == "all" or not attrs:
        return True

    if attrs.get('unofficial'):
        if version not in UA_BASED:
            return False

    first = attrs.get('first')
    if first:
        fl = first.lower()
        if 'a2ae' in fl:
            if version != "a2ae":
                return False
        elif 'unabandoned' in fl:
            if version not in UA_BASED:
                return False
        else:
            m = re.search(r'v?(\d+(?:\.\d+)+)', fl)
            if m and VERSION_TUPLE[version] < _parse_version_tuple(m.group(1)):
                return False
    return True


def filter_graph(full_graph, version, area_sets=None):
    graph = nx.DiGraph()
    graph.graph["version"] = version

    authoritative = None
    if area_sets:
        if version in area_sets:
            authoritative = area_sets[version]
        elif version == "ua" and "a2ae" in area_sets:
            authoritative = area_sets["a2ae"]
    allowed_unofficial = version in UA_BASED

    kept = {}
    base_allowed = {}
    for node, attrs in full_graph.nodes(data=True):
        q, base = split_qualifier(node)
        if not base:
            continue
        if not qualifier_matches(q, version):
            continue
        if base not in base_allowed:
            base_attrs = full_graph.nodes[base] if base in full_graph.nodes else {}
            ok = True
            if base_attrs.get('unofficial') and not allowed_unofficial:
                ok = False
            if authoritative is not None:
                in_set = base in authoritative
                if allowed_unofficial and base_attrs.get('unofficial'):
                    in_set = True
                ok = ok and in_set
            else:
                ok = ok and page_matches(base_attrs, version)
            base_allowed[base] = ok
        if base_allowed[base]:
            kept[node] = base
            if base in full_graph.nodes:
                if base in graph.nodes:
                    graph.nodes[base].update(full_graph.nodes[base])
                else:
                    graph.add_node(base, **full_graph.nodes[base])

    for u, v, data in full_graph.edges(data=True):
        if u in kept and v in kept:
            if kept[u] == kept[v]:
                continue
            graph.add_edge(kept[u], kept[v], weight=data.get('weight', 1), desc=data.get('desc', ''))

    return graph


def display_version(version):
    return "UA" if version == "ua" else version


def main():
    if Path("map_all").is_file():
        print("Loaded full database map!")
        full_graph = get_graph("map_all")
    elif Path("map").is_file():
        print("Old legacy map file detected.")
        rebuild = input(
            "Rebuild the map from the wiki for the new version? "
            "Warning: some things do not work as expected with the old map file. (Y/n): "
        ).strip().lower() != 'n'
        if rebuild:
            print("Generating a fresh map from https://wiki.b3313.org/wiki/List_of_Areas")
            full_graph = make_graph()
            save_graph(full_graph, "map_all")
        else:
            print("Loaded legacy database map (treating it as 'all versions', not saved)!")
            full_graph = get_graph("map")
            full_graph.graph["version"] = "all"
    else:
        print("No map detected. Generating one now from https://wiki.b3313.org/wiki/List_of_Areas")
        full_graph = make_graph()
        save_graph(full_graph, "map_all")

    area_sets = fetch_version_areas()

    doDraw = input("Draw map? Warning, will be pretty incomprehensible. (y/n): ").lower() == 'y'

    MAIN_ABBREV = {'1': "1.0.2", '1.0': "1.0.2", 'u': "ua", 'ua2a': "ua",
                   'unabandoned': "ua", 'o': "other", 'l': "legacy", 'b': "back"}
    SUB_ABBREV = {'1': "1.0", 'b': "back"}

    version = None
    while version is None:
        print("Main versions: UA, 1.0.2")
        choice = input(
            "Which B3313 version? (UA / 1.0.2 / other-legacy): "
        ).strip().lower().lstrip('v')
        if choice in MAIN_ABBREV:
            if choice == '1.0':
                print("Note: '1.0' on the main menu selects 1.0.2. For the legacy v1.0, use other-legacy and choose 1.0.")
            choice = MAIN_ABBREV[choice]
        if choice in ("ua", "1.0.2"):
            version = choice
        elif choice in ("other", "legacy", "other-legacy", "other/legacy"):
            sub = input(
                "Other/legacy versions (1.0 / 0.9 / 0.7 / 0.6.3 / 0.4 / all), back [b]: "
            ).strip().lower().lstrip('v')
            if sub in SUB_ABBREV:
                sub = SUB_ABBREV[sub]
            if sub in ("back", "main", "return", "menu"):
                continue
            if sub in LEGACY_VERSIONS:
                version = sub
            else:
                print(f"Unknown version '{sub}', back to the main menu.")
        else:
            continue
    print(f"Selected version: {display_version(version)}")

    graph = filter_graph(full_graph, version, area_sets)
    print(f"Version '{display_version(version)}': {len(graph.nodes())} areas, {len(graph.edges())} connections!")

    aliases = {}
    for node in graph.nodes():
        q, base = split_qualifier(node)
        aliases[base.lower()] = node
        aliases[node.lower()] = node

    def resolve_area(name):
        return aliases.get(name.lower())

    if doDraw:
        draw_graph(graph)

    while True:
        startingPoint = input("\nStart Stage (e.g., 'Castle Grounds'): ").strip()
        endingPoint = input("Goal Stage (e.g., 'Vanilla Lobby'): ").strip()

        start = resolve_area(startingPoint)
        goal = resolve_area(endingPoint)

        if start is None:
            print(f"Error: '{startingPoint}' is not recognized in the database for version '{display_version(version)}'.")
            continue
        if goal is None:
            print(f"Error: '{endingPoint}' is not recognized in the database for version '{display_version(version)}'.")
            continue

        avoidRNG = input("avoid RNG?(y/n): ").lower() == 'y'
        avoidDeaths = input("avoid necessary deaths?(y/n): ").lower() == 'y'
        avoidCaps = input("avoid Caps?(y/n): ").lower() == 'y'
        print("Finding path...")

        try:
            path = navigate_forward_path(
                graph,
                startPoint=start,
                endPoint=goal,
                avoidRNG=avoidRNG,
                avoidCaps=avoidCaps,
                avoidDeaths=avoidDeaths
            )
            print("\nDone! Follow the path below chronologically:")
            print("\n".join(path))
        except dijkstar.algorithm.NoPathError:
            print("Unable to find path.")

        print("\npress Ctrl C or close the window to exit. Otherwise, the program will now loop.")

def record_edge_candidate(edge_candidates, source, target, description, kind):

    if source == target:
        return

    key = (source, target)

    if key not in edge_candidates:
        edge_candidates[key] = {
            "two_way": None,
            "two_way_reverse": None,
            "leading_away": None,
            "leading_here": None,
        }

    if description and edge_candidates[key][kind] is None:
        edge_candidates[key][kind] = description


def resolve_edge_description(candidates):

    if candidates.get("leading_here"):
        return candidates["leading_here"]

    if candidates.get("leading_away"):
        return candidates["leading_away"]

    if candidates.get("two_way"):
        return candidates["two_way"]

    return candidates.get("two_way_reverse", "")


def _is_area_href(href):
    if not href or not href.startswith("/wiki/"):
        return False
    path_part = href[len("/wiki/"):]
    if ":" in path_part:
        return False
    skip_pages = {"List_of_Areas", "Main_Page", "Game_Features"}
    if any(path_part == s or path_part.startswith(s + "/") for s in skip_pages):
        return False
    return True


def _extract_name_links(item):
 
    text = item.get_text(" ", strip=True)
    if ":" not in text:
        return []

    name_part_text = text.split(":", 1)[0].strip()
    if not name_part_text:
        return []

    discovered = []
    for anchor in item.find_all("a"):
        a_href = anchor.get("href", "")
        a_text = (anchor.string or anchor.get_text() or anchor.get("title") or "").strip()
        if not a_text:
            continue

        if a_text not in name_part_text:
            continue

        if _is_area_href(a_href):
            canonical_title = anchor.get("title") or a_href[len("/wiki/"):].replace("_", " ")
            discovered.append((a_text, a_href, canonical_title))

    return discovered


def _valid_edge(s_node, t_node):
    if s_node == t_node:
        return False
    if s_node == "Sunken Castle" and "castle grounds" in t_node.lower():
        return False
    return True


def _extract_page_meta(soup):
    meta = {}
    first = None
    for th in soup.find_all(['th', 'td']):
        if th.get_text(strip=True).lower() == 'first appearance':
            nxt = th.find_next(['th', 'td'])
            if nxt:
                first = nxt.get_text(" ", strip=True)
            break
    meta['first'] = first
    body = soup.get_text(' ', strip=True).lower()
    meta['unofficial'] = 'only present in unofficial versions' in body
    return meta


def make_graph():
    stageExceptions = []
    stages = {}          
    scanned = set()      
    graph = nx.DiGraph()
    graph.graph["version"] = "all"
    page_meta = {}

    edge_candidates = {}

    with requests.Session() as sess:
        sess.headers.update({'User-Agent': 'B3313 Mapper'})

        print("Connecting to layout index page...")
        r1 = sess.get("https://wiki.b3313.org/wiki/List_of_Areas")
        tablesoup = BeautifulSoup(r1.content, 'html.parser')

        content_div = tablesoup.find("div", class_="mw-parser-output")
        search_root = content_div if content_div else tablesoup
        for anchor in search_root.find_all('a'):
            href = anchor.get('href')
            if not _is_area_href(href):
                continue

            name = anchor.string or anchor.get_text() or anchor.get('title') or ''
            name = str(name).strip()

            if name and name not in stages:
                stages[name] = str(href)

        if len(stages) == 0:
            print("Error: Unable to read any area links from the index page.")
            return graph

        print(f"Found {len(stages)} areas from index. Scanning warp pages (may discover more)...")

        scan_queue = list(stages.keys())
        scan_index = 0

        while scan_index < len(scan_queue):
            stage = scan_queue[scan_index]
            scan_index += 1

            if stage in scanned or str(stage) in stageExceptions:
                continue
            scanned.add(stage)

            # Progress display.
            total_so_far = len(scan_queue)
            current_index = scan_index
            percent = (current_index / total_so_far) * 100
            bar_length = 20
            filled_length = int(round(bar_length * current_index / float(total_so_far)))
            bar = '█' * filled_length + '░' * (bar_length - filled_length)

            display_name = stage if len(stage) <= 25 else stage[:22] + "..."
            sys.stdout.write(f"\rScanning: [{bar}] {percent:.1f}% ({current_index}/{total_so_far}) ({display_name:<25})")
            sys.stdout.flush()

            href_path = stages.get(stage)
            if not href_path:
                continue
            if href_path.startswith("http"):
                stage_url = href_path
            else:
                stage_url = f"https://wiki.b3313.org{href_path}"

            try:
                time.sleep(0.04)
                r2 = sess.get(stage_url)
                if r2.status_code != 200:
                    continue
                warpsoup = BeautifulSoup(r2.content, 'html.parser')
            except Exception:
                continue

            first_heading = warpsoup.find('h1', id='firstHeading')
            if first_heading:
                canonical_stage = first_heading.get_text(' ', strip=True)
            else:
                canonical_stage = stage

            page_meta[canonical_stage] = _extract_page_meta(warpsoup)

            for heading in warpsoup.find_all(["h2", "h3", "h4", "h5", "h6"]):
                headline = heading.find(class_="mw-headline")

                if headline:
                    heading_text = headline.get_text(" ", strip=True).lower()
                    heading_id = str(headline.get("id", "")).replace("_", " ").lower().strip()
                else:
                    heading_text = heading.get_text(" ", strip=True).lower()
                    heading_id = str(heading.get("id", "")).replace("_", " ").lower().strip()

                section = None

                if heading_text == "two-way" or heading_id == "two-way":
                    section = "two-way"
                elif heading_text == "leading here" or heading_id == "leading here":
                    section = "leading here"
                elif heading_text == "leading away" or heading_id == "leading away":
                    section = "leading away"

                if section is None:
                    continue

                container = None
                for next_element in heading.find_all_next():
                    if next_element.name in ["h2", "h3", "h4", "h5", "h6"]:
                        break
                    if next_element.name in ["ul", "ol", "table"]:
                        container = next_element
                        break

                if not container:
                    continue

                for item in container.find_all(["li", "tr"]):
                    text = item.get_text(" ", strip=True)
                    if ":" not in text:
                        continue

                    try:
                        name_part, desc_part = text.split(":", 1)
                        name_part = name_part.strip()
                        desc_part = desc_part.strip()
                    except ValueError:
                        continue

                    for discovered_name, discovered_href, canonical_title in _extract_name_links(item):
                        if discovered_name and discovered_name not in stages:
                            stages[discovered_name] = discovered_href
                            scan_queue.append(discovered_name)
                        if canonical_title and canonical_title not in stages:
                            stages[canonical_title] = discovered_href
                            scan_queue.append(canonical_title)

                    if section == "two-way":
                        for sub_name in name_part.split('/'):
                            sub_name = sub_name.strip()

                            if not _valid_edge(canonical_stage, sub_name):
                                continue

                            record_edge_candidate(
                                edge_candidates,
                                canonical_stage,
                                sub_name,
                                desc_part,
                                "two_way"
                            )

                            if _valid_edge(sub_name, canonical_stage):
                                record_edge_candidate(
                                    edge_candidates,
                                    sub_name,
                                    canonical_stage,
                                    desc_part,
                                    "two_way_reverse"
                                )

                    elif section == "leading here":
                        for sub_name in name_part.split('/'):
                            sub_name = sub_name.strip()

                            if _valid_edge(sub_name, canonical_stage):
                                
                                record_edge_candidate(
                                    edge_candidates,
                                    sub_name,
                                    canonical_stage,
                                    desc_part,
                                    "leading_here"
                                )

                    elif section == "leading away":
                        for sub_name in name_part.split('/'):
                            sub_name = sub_name.strip()

                            if _valid_edge(canonical_stage, sub_name):
                               
                                record_edge_candidate(
                                    edge_candidates,
                                    canonical_stage,
                                    sub_name,
                                    desc_part,
                                    "leading_away"
                                )

        for (source, target), candidates in edge_candidates.items():
            description = resolve_edge_description(candidates)

            graph.add_edge(
                source,
                target,
                weight=1,
                desc=description
            )

        for node in graph.nodes():
            meta = page_meta.get(node)
            if meta:
                graph.nodes[node]['first'] = meta['first']
                graph.nodes[node]['unofficial'] = meta['unofficial']

        for page, meta in page_meta.items():
            if page not in graph.nodes:
                graph.add_node(page, first=meta.get('first'), unofficial=meta.get('unofficial'))

        sys.stdout.write("\n")
        print(f"Discovery complete. Scanned {len(scanned)} pages total.")
        return graph


def save_graph(graph:nx.DiGraph, filename="map_all"):
    with open(filename, 'wb') as graphFile:
        pickle.dump(graph, graphFile)
    print(f"Success! Built database with {len(graph.edges())} total connections.")

def get_graph(filename="map_all"):
    with open(filename, 'rb') as graphFile:
        return pickle.load(graphFile)

def draw_graph(graph:nx.DiGraph):
    pos = nx.circular_layout(graph)
    colors = [random.choice('rgbywkc') for _ in graph.edges()]
    nx.draw(graph,with_labels=True,pos=pos,width=1,edge_color=colors,node_size=100,font_size=10)
    pylab.show()

def navigate_forward_path(drawGraph:nx.DiGraph, startPoint:str, endPoint:str, avoidRNG=False, avoidCaps=False, avoidDeaths=False):
    navgraph = dijkstar.Graph(undirected=False)

    for edge in drawGraph.edges():
        u, v = edge
        edge_data = drawGraph.get_edge_data(u, v)
        desc = edge_data.get('desc', '').lower()

        skip = False
        if avoidRNG and "random" in desc:
            skip = True
        if avoidCaps and any(cap in desc for cap in ["vanish cap", "metal cap", "wing cap", "fly"]):
            skip = True
        if avoidDeaths and "die" in desc:
            skip = True

        if not skip:
            navgraph.add_edge(u, v, edge_data['desc'])

    raw_path = dijkstar.find_path(
        navgraph,
        startPoint,
        endPoint,
        cost_func=lambda u,v,e,p: 1
    )

    forward_instructions = []
    node_sequence = raw_path.nodes

    for i in range(len(node_sequence) - 1):
        current_node = node_sequence[i]
        next_node = node_sequence[i+1]

        warp_description = drawGraph.get_edge_data(current_node, next_node)['desc']
        forward_instructions.append(
            f"From [{current_node}] to [{next_node}]: {warp_description}"
        )

    return forward_instructions

if __name__ == "__main__":
    main()