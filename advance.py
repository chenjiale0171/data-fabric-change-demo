"""Generate only synthetic monitoring data and commit one coherent version."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'environment.json'
BASE = date(2026, 12, 9)
STATIONS = [{'station_id': 'ST-01', 'region': '北区'}, {'station_id': 'ST-02', 'region': '南区'}]


def column(name, dtype, definition, *, key=False, unit=''):
    return {'name': name, 'type': dtype, 'definition': definition, 'key': key, 'unit': unit}


def package(revision, count, humidity, fahrenheit):
    unit = '°F' if fahrenheit else '°C'
    metrics = [column('observation_id', 'TEXT', '合成观测记录的唯一编号', key=True),
               column('station_id', 'TEXT', '采集本记录的站点编号'),
               column('sample_day', 'TEXT', '观测日期，格式为 YYYY-MM-DD'),
               column('air_temperature', 'REAL', '采集时的环境空气温度', unit=unit)]
    if humidity:
        metrics.append(column('humidity_pct', 'REAL', '环境空气相对湿度', unit='%'))
    metrics.append(column('wind_speed_ms', 'REAL', '采集时的环境风速', unit='m/s'))
    rows = []
    for index in range(count):
        temp = 13.0 + index % 17 * .35
        row = {'observation_id': f'OBS-{index + 1:04}', 'station_id': STATIONS[index % 2]['station_id'],
               'sample_day': (BASE + timedelta(days=index // 10)).isoformat(),
               'air_temperature': round(temp * 9 / 5 + 32 if fahrenheit else temp, 2)}
        if humidity:
            row['humidity_pct'] = 48.0 + index % 29
        row['wind_speed_ms'] = round(1.4 + (index % 11) * .25, 2)
        rows.append(row)
    return {'format': 'data-fabric-tabular/v1', 'revision': revision, 'synthetic': True,
            'sequence': {'count': count, 'humidity': humidity, 'fahrenheit': fahrenheit},
            'tables': {
                'stations': {'label': '环境监测站点', 'rows': STATIONS,
                    'columns': [column('station_id', 'TEXT', '环境监测站点编号', key=True),
                                column('region', 'TEXT', '站点所在区域')]},
                'observations': {'label': '环境温度观测', 'columns': metrics, 'rows': rows,
                    'foreign_keys': [{'from': 'station_id', 'table': 'stations', 'to': 'station_id'}]},
            }}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scenario', choices=['auto', 'reset', 'append', 'humidity', 'fahrenheit'],
                        default='auto', nargs='?')
    scenario = parser.parse_args().scenario
    old = json.loads(DATA.read_text()) if DATA.exists() else None
    config = old['sequence'] if old else {}
    count = config.get('count', 20)
    humidity = config.get('humidity', False)
    fahrenheit = config.get('fahrenheit', False)
    if scenario == 'auto':
        scenario = ('append' if count == 20 else 'humidity' if not humidity
                    else 'fahrenheit' if not fahrenheit else 'append')
    if scenario == 'reset':
        count, humidity, fahrenheit = 20, False, False
    elif scenario == 'append':
        # Keep the demonstration file small and continue changing recent records at steady state.
        if count >= 200:
            count = 20
        else:
            count += 10
    elif scenario == 'humidity':
        humidity = True
    elif scenario == 'fahrenheit':
        fahrenheit = True
    if old and config == {'count': count, 'humidity': humidity, 'fahrenheit': fahrenheit}:
        return
    result = package((old['revision'] + 1) if old else 1, count, humidity, fahrenheit)
    temporary = DATA.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temporary.replace(DATA)


if __name__ == '__main__':
    main()
