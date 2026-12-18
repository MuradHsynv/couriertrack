# codex/dispatch-map

Depends on #34 (React), #33 (pin storage), #32 (orders) and #30 (gateway).
The map is a dispatcher tool. Protect staff routes before public deployment.
Use the Dispatch map navigation item or /#/map. Search by reference or
recipient and filter by courier or status. For each page of 40 orders,
select a marker or order, choose Pickup or Destination, click the map or
enter coordinates, and confirm Save pin. Open order uses the same assignment
and delivery actions as the order list. Closed parcels remain read-only.
There is no automatic address matching, route calculation or courier GPS here.

The frontend uses Leaflet with local styles and configurable raster tiles.
On localhost only, the default is [OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/)
with attribution and origin-only referrers. No background prefetch or offline
tile store. Other hosts must set VITE_TILE_URL (HTTPS with {z}, {x} and {y})
and VITE_TILE_CREDIT at build time. Use a licensed provider or self-hosted
tiles. Check its usage limits, privacy, credit requirements and browser key
restrictions. Do not put secrets in VITE variables. Set VITE_MAP_CENTER
to latitude,longitude. The default is Baku. Map providers receive requests
for the visible area. No order IDs, recipient names or addresses are sent by
the application to the tile server. Verify privacy terms before live use.

Codex assisted Ayaz with the Leaflet module, provider settings, styles,
tests and documentation. Leaflet and TypeScript definitions are locked in
the frontend package manifest and lockfile. Human review pending.
Use the disposable Playwright stack from frontend/README.md. The map test
blocks tile requests and checks manual input, saved points, stale edits and
reloads. These screenshots use fictional records and example coordinates.

![Desktop](dispatch-map/map-desktop.png)
![Mobile](dispatch-map/map-mobile.png)

## Для защиты

Карта показывает сохранённые точки заказов. Синие отметки обозначают
получение, оранжевые — доставку. Выбираем заказ и место, затем подтверждаем
координаты. Если другой диспетчер изменил точку, сервер возвращает конфликт.
При отключении карты координаты можно ввести вручную. Это не GPS курьера.
