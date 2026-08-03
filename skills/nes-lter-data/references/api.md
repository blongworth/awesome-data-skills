# NES-LTER MCP/API reference

Read this file when the task needs exact CLI arguments, endpoint mappings, configuration, or optional MCP setup.

## Bundled client

The primary interface is `scripts/nes_lter.py`; it uses only Python's standard library and returns JSON. Its subcommands are `stations`, `cruises`, `casts`, `profile`, `query-ctd`, `rows`, `schema`, `track`, and `resolve-variable`. Run `python3 scripts/nes_lter.py --help` for options.

The optional MCP server is available from [blongworth/nes-lter-mcp](https://github.com/blongworth/nes-lter-mcp). If it is connected, its tool names correspond to the client subcommands and may be used instead of spawning the script.

## MCP tools

| Tool | Main arguments | Use |
| --- | --- | --- |
| `list_stations` | `refresh?` | Station catalog with coordinates, depth, and provenance. |
| `find_cruises` | `year`, `season?`, `cruise_type?`, `refresh?` | Filter cruises by start date, meteorological season, and type. Default type is `NES-LTER`. |
| `list_casts` | `cruise_name`, `station?`, `max_distance_km?`, `offset?`, `limit?`, `refresh?` | Bounded cast discovery and nearest-station matching. |
| `get_cast_profile` | `cruise_name`, `cast_number`, `variable?`, `include_points?`, `depth_min?`, `depth_max?` | One CTD profile. |
| `query_ctd` | `station?`, `variable?`, `year?`, `season?`, `cruise_name?`, `cruise_type?`, `max_distance_km?`, `include_points?`, `depth_min?`, `depth_max?`, `limit?`, `refresh?` | Batch CTD query; provide `cruise_name` or `year`. |
| `get_station_profile` | Station/profile arguments | Compatibility wrapper; prefer `query_ctd`. |
| `list_dataset_rows` | `dataset`, `cruise_name`, `station?`, `variable?`, `start_time?`, `end_time?`, `offset?`, `limit?`, `refresh?` | Filter rows in cruise datasets. |
| `get_cruise_track` | `cruise_name` | Returns a track URL and provenance. |
| `get_dataset_schema` | `dataset`, `cruise_name` | Returns columns/schema and an example row. |
| `resolve_variable` | `name`, `cruise_name?`, `dataset?` | Maps friendly names to candidate columns. |

The MCP also exposes `nes-lter://stations` and `nes-lter://variable-aliases` resources and a station-profile prompt.

## API endpoint mapping

The default base URL is `https://nes-lter-api.whoi.edu`.

| Data | Path |
| --- | --- |
| Stations | `/api/stations/file.csv` |
| All CTD cruises | `/api/ctd/cruises/all` |
| Cast metadata | `/api/ctd/metadata/{cruise}.csv` |
| One cast | `/api/ctd/cast/{cruise}/{cast}.csv` |
| CTD schema/casts | `/api/ctd/casts/{cruise}.csv` |
| Underway | `/api/underway/{cruise}.csv` |
| Underway headers | `/api/underway/get_column_headers/{cruise}` |
| Bottles | `/api/ctd/bottles/{cruise}.csv` |
| Bottle summary | `/api/ctd/bottle_summary/{cruise}.csv` |
| Nutrients | `/api/nut/{cruise}.csv` |
| HPLC | `/api/hplc/{cruise}.csv` |
| Chlorophyll | `/api/chl/{cruise}.csv` |
| Events | `/api/events/{cruise}.csv` |
| Event history | `/api/events/history/{cruise}` |
| Cruise track | `/cruise/{cruise}/track/` |

The bundled client is the portable fallback. The MCP adds server-side retries, caching, bounded concurrency, resources, and richer tool discovery when available.

## Configuration

- `NES_LTER_API_BASE_URL`: compatible API base URL override.
- `NES_LTER_CACHE_TTL`: in-memory cache duration in seconds; default `900`.
- `NES_LTER_MAX_CONCURRENCY`: concurrent API requests; default `8`.

The server retries transient HTTP errors and timeouts up to three attempts. A caller should still keep requests bounded and should not treat retries as evidence that a failed query succeeded.
