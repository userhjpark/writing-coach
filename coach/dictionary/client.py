"""Search and view requests. Raw responses are cached so R1 can compare against them."""
import hashlib
import re
from pathlib import Path

import requests

from coach.dictionary.headword import display_headword, variants
from coach.dictionary.parse import parse_search, parse_view
from coach.metrics.morph import tokenize

BASE = "https://opendict.korean.go.kr/api"
KINDS = ("word", "idiom", "proverb")
MAX_SENSES = 4  # view requests per search
MAX_SIMILAR = 2  # extra candidates per search, from the 비슷한말 of the results
MAX_POINTER_WORDS = 3  # a definition this short, ending in 다, only points to another form
MARKER = re.compile(r"^\((?:속되게|낮잡아|비속하게)\)\s*")
BY = ("headword", "meaning")  # meaning: search the 뜻풀이 (advanced=y, target=9)


def _content(text: str) -> list:
    return [t.form for t in tokenize(text) if t.tag[:1] in {"N", "V", "X", "M"}]


class DictionaryError(RuntimeError):
    """The message is safe to show: it never contains the request URL or the key."""


class DictionaryClient:
    def __init__(self, key: str, cache_dir: Path | None = None, get=requests.get):
        self._key = key
        self._cache_dir = cache_dir
        self._get = get

    def _request(self, endpoint: str, params: dict, cache_name: str) -> dict:
        try:
            response = self._get(
                f"{BASE}/{endpoint}",
                params={"key": self._key, "req_type": "json", **params},
                timeout=10,
            )
        except requests.RequestException as error:
            raise DictionaryError(f"Could not reach the dictionary ({type(error).__name__}).") from None
        if response.status_code != 200:
            raise DictionaryError(f"The dictionary returned HTTP {response.status_code}.")
        try:
            body = response.json()
        except ValueError:
            raise DictionaryError("The dictionary did not return JSON.") from None
        if "error" in body:
            code = str(body["error"].get("error_code", "?"))
            raise DictionaryError(f"The dictionary reported error code {code}.")
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            (self._cache_dir / cache_name).write_text(response.text, encoding="utf-8")
        return body

    def _hits(self, query: str, kind: str, target: int | None = None, **extra) -> list:
        digest = hashlib.sha256(query.encode()).hexdigest()[:12]
        params = {"q": query, "advanced": "y", "type1": kind,
                  "method": "exact" if kind == "word" and not target else "include", **extra}
        if target:
            params["target"] = target
        body = self._request("search", params,
                             f"search_{kind}{f'_t{target}' if target else ''}_{digest}.json")
        return parse_search(body)

    def _find(self, query: str, kind: str, by: str = "headword") -> list:
        if by == "meaning":  # the words whose 뜻풀이 contains the query
            return self._hits(query, kind, target=9)[:MAX_SENSES]
        hits = self._hits(query, kind)
        if kind == "word" and not query.endswith("다"):
            # An exact search for 기진맥진 finds only the noun, so try 기진맥진하다 too.
            return self._hits(query + "하다", kind)[:2] + hits[:MAX_SENSES - 1]
        if kind != "word" and not hits and " " in query:
            # Whole idioms often match nothing: search the first word, closest headwords first.
            words = _content(query)
            if words:
                hits = self._hits(words[0], kind, num=100)
                hits.sort(key=lambda h: -len(set(words) & set(_content(display_headword(h[0])))))
        return hits[:MAX_SENSES]

    def search(self, query: str, kind: str, by: str = "headword") -> list:
        results = []
        for raw, code in self._find(query, kind, by):
            view = parse_view(
                self._request("view", {"method": "target_code", "q": code}, f"view_{code}.json")
            )
            if view is None:
                continue
            results.append({
                "target_code": code,
                "kind": kind,
                "headword_raw": raw,
                "headword": display_headword(raw),
                "variants": variants(raw),
                **view,
                "example_note": None if view["examples"] else "예문 없음",
            })
        return self._prefer_plain(results, kind) + self._similar_candidates(results, kind)

    @staticmethod
    def pointer(definition: str, headword: str) -> str | None:
        """The plainer form a definition only points to ("(속되게) 녹초가 되다." -> 녹초가 되다), else None.
        A real definition is longer than a few words, so it is never taken for a pointer."""
        text = MARKER.sub("", str(definition or "").strip()).rstrip(". ").strip()
        words = text.split()
        if (not text or len(words) > MAX_POINTER_WORDS or not text.endswith("다") or "," in text
                or "(" in text or text == headword):
            return None
        return text

    @staticmethod
    def insert_form(target: str):
        """("녹초", "녹초가 되다") for a pointer of the shape "<noun>이/가 되다", else None."""
        match = re.fullmatch(r"(\S+?)(?:이|가) 되다", target)
        return (match.group(1), target) if match else None

    def _plain_entry(self, target: str, kind: str) -> dict | None:
        """The dictionary entry whose headword is exactly `target`, or None. Dictionary calls only."""
        for where in dict.fromkeys([kind, "idiom" if " " in target else "word"]):
            try:
                for raw, code in self._hits(target, where)[:MAX_SENSES]:
                    if target not in variants(raw) and display_headword(raw) != target:
                        continue
                    view = parse_view(self._request("view", {"method": "target_code", "q": code}, f"view_{code}.json"))
                    if view:
                        return {"target_code": code, "kind": where, "headword_raw": raw,
                                "headword": display_headword(raw), "variants": variants(raw), **view,
                                "example_note": None if view["examples"] else "예문 없음"}
            except DictionaryError:
                continue
        return None

    def _prefer_plain(self, results: list, kind: str) -> list:
        """Suggest the plain, common form: an entry marked (속되게), or whose definition only points to another
        form, is replaced by that form when the dictionary has it. Otherwise the entry stays."""
        plain, known = [], {r["target_code"] for r in results}
        for result in results:
            target = self.pointer(result["definition"], result["headword"])
            found = self._plain_entry(target, kind) if target else None
            if found is None and target and self.insert_form(target):
                # The dictionary has no entry "녹초가 되다", but it has the noun 녹초 (example: "{녹초가} 되어 잠이 들다."):
                # suggest the noun's entry, and the box gets the plain form the definition names.
                noun, form = self.insert_form(target)
                found = self._plain_entry(noun, "word")
                if found is not None:
                    found = {**found, "insert_as": form}
            if found is None:
                plain.append(result)
            elif found["target_code"] not in known:
                known.add(found["target_code"])
                plain.append({**found, "plainer_than": result["headword"]})
        return plain

    def _similar_candidates(self, results: list, kind: str) -> list:
        """The 비슷한말 of the results as extra candidates: dictionary calls only, no model call.
        One that cannot be read is skipped; the main results are never lost."""
        known = {r["target_code"] for r in results}
        extra = []
        for result in results:
            for similar in result["similar"]:
                if len(extra) >= MAX_SIMILAR:
                    return extra
                if similar["target_code"] in known:
                    continue
                known.add(similar["target_code"])
                try:
                    view = parse_view(self._request(
                        "view", {"method": "target_code", "q": similar["target_code"]},
                        f"view_{similar['target_code']}.json"))
                except DictionaryError:
                    continue
                if view is None:
                    continue
                raw = view["word_raw"] or similar["word"]
                extra.append({
                    "target_code": similar["target_code"], "kind": kind, "headword_raw": raw,
                    "headword": display_headword(raw), "variants": variants(raw), **view,
                    "example_note": None if view["examples"] else "예문 없음",
                    "via": result["headword"],
                })
        return extra
