from pathlib import Path
import json


def _load_cache(
    match_ids: list[int], cache_dir: str = "match_cache/metadata"
) -> tuple[dict[int, dict], list[int]]:
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(exist_ok=True, parents=True)
    cache = {}
    missing = []
    for match_id in match_ids:
        cache_path = cache_dir / f"{match_id}.json"
        if cache_path.exists():
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    cache[match_id] = json.load(f)
            except json.JSONDecodeError:
                print(f"Error decoding JSON from {cache_path} - treating as missing")
                missing.append(match_id)
        else:
            missing.append(match_id)

    print(f"Loaded {len(cache)} matches from cache, {len(missing)} matches to fetch\n")
    return cache, missing


def _save_cache(
    match_id: int, data: dict, cache_dir: str = "match_cache/metadata"
) -> None:
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(exist_ok=True, parents=True)

    match_id = int(match_id)
    cache_path = cache_dir / f"{match_id}.json"
    tmp_path = cache_path.with_suffix(".tmp")

    tmp_path.write_text(
        json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8"
    )
    tmp_path.replace(cache_path)


def check_cache(api, match_ids: list[int]) -> list[dict]:
    cache, missing = _load_cache(match_ids)

    if len(missing) > 1:
        fetched = api.get_matches_metadata_bulk(missing)

        for meta in fetched:
            mid = meta.get("match_id", None)
            if mid is None:
                continue
            mid = int(mid)
            _save_cache(mid, meta)
            cache[mid] = meta

    return [cache[mid] for mid in match_ids if mid in cache]
