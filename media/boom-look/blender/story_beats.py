"""Такты ролика «беда -> решение -> новая беда»: имя, длительность. Общие для 3D (story.py) и сборки (../../boom-explainer/story_film.py)."""
B = [('dark', 3.6), ('lamp', 2.6), ('wires', 3.4), ('clear', 1.4), ('panel', 2.6), ('sunset', 2.0), ('batt', 2.6), ('cloudy', 3.4), ('batt2', 2.4), ('dec', 2.8), ('turn', 3.4), ('half', 2.6), ('double', 3.4), ('wind', 3.0), ('thick', 2.6), ('march', 2.6), ('narrow', 2.4), ('side', 2.4), ('rocks', 3.4), ('gap', 3.4)]
S, t = {}, 0.
for n, d in B: S[n] = t; t += d
END3D = t
