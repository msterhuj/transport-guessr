import json

with open('rennes-metro-stations.geojson', 'r', encoding='utf-8') as f:
    stations_data = json.load(f)
with open('rennes-metro-lines.geojson', 'r', encoding='utf-8') as f:
    lines_data = json.load(f)

final_data = {
    "name": "Rennes",
    "center": [48.1173, -1.6778],
    "zoom": 12,
    "line_colors": {
        "A": "#FF5733",
        "B": "#33FF6D"
    },
    "metro": {
        "stations": [],
        "lines": []
    }
}

for feature in stations_data.get('features', []):
    station = feature.copy()
    del station['properties']['geo_point_2d']
    del station['properties']['x_cc48']
    del station['properties']['y_cc48']
    del station['properties']['x_wgs84']
    del station['properties']['y_wgs84']
    final_data['metro']['stations'].append(station)

for feature in lines_data.get('features', []):
    line = feature.copy()

    del line['properties']['geo_point_2d']
    del line['properties']['ouvrage']
    del line['properties']['exploitation']
    del line['properties']['longueur']

    final_data['metro']['lines'].append(line)

# write final stations data to rennes.json
with open('rennes.json', 'w+', encoding='utf-8') as f:
    json.dump(final_data, f, ensure_ascii=False, indent=4)