# Ущелье сплошной трассой, км 101–171
Одна система координат (метры от 75,98; 42,605), подробный слой по 500 м, средний по 2 км, дальний целиком. Любое место: `gorge.py`, пролёт: `fly.py`.

Собрать заново (T, G, M, D: папки под снимки, полосы, маски, квадраты):
```
python3 strips.py T G 101 173
python3 road_auto.py G road.npz && python3 rail_auto.py G rail.npz && python3 river_auto.py G M road.npz
python3 pack.py road.npz rail.npz M trace.npz          # готовая разметка уже лежит в trace.npz
python3 tiles.py trace.npz T D && python3 houses.py D && python3 check.py D
python gorge.py D 131+300,4.6,5 131+520,-3,8 26 out.png 960x540 12 фото|белый
```
Точность: снимок около 0,5 м, разметка дороги, рельсов и реки несколько метров, высоты около 30 м на точку (SRTM). Придумано для вида, не съёмка: мелкая неровность скал, камни и кусты у обочины, форма деревьев, высота и окна домов, машины, уровень воды с точностью до пары метров.
Источники для титров: SRTM/USGS, Mapzen, Esri World Imagery, OpenStreetMap (ось маршрута).

## Где ставить опоры
Разделитель: `median_strip.py` (выпрямленная дорога из полос `gs/`), `median_fit.py`, `median_fit2.py` → `median.npy`. Ширина ограничена 3,6 м: снимки шире не показывают, проверено глазами.
Края дороги через 25 м: `place.py trace.npz T D place.npz`. Карта и таблица: `place_map.py place.npz median.npy ../out/opory`. Разрезы: `sections.py`.
Пороги «свободно / с работами / нельзя» выбраны нами для предварительного отбора, это не норма.

## Расчёт опор
- `opory_raschet.py` собирает `out/opory/raschet-opor.xlsx` (формулы живые, свет берёт из `opory_svet.py`).
- `opory_chertezh.py` рисует `tipy-opor.png`, `zapros_zavod.py` делает запрос на завод.
- Расчёт предварительный: массы, размеры панели 500 Вт, светораспределение и грунт приняты оценочно.
