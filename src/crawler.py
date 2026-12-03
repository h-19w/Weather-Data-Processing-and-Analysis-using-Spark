# coding:utf-8
import urllib.request
import urllib.error
import http.client
import time
import json
import csv
import os



class Crawler:
    def get_html(self, url):
        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        for attempt in range(5):
            try:
                request = urllib.request.Request(
                    url,
                    headers=headers
                )

                with urllib.request.urlopen(request, timeout=20) as response:
                    return response.read().decode("utf-8")

            except (
                http.client.RemoteDisconnected,
                urllib.error.URLError,
                TimeoutError,
                ConnectionError
            ) as e:

                if attempt == 4:
                    print("Request failed after 5 attempts:", e)
                    return None

                wait_time = 2 ** attempt

                print(
                    f"Request failed. Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

    def parse_json(self, url):
        obj = self.get_html(url)
        if obj:
            json_obj = json.loads(obj)
        else:
            json_obj = list()
        return json_obj

    def write_csv(self, file, data):
        """Write to CSV (automatically write the header"""
        if not data:
            return
        with open(file, 'w', newline='', encoding='utf-8-sig') as f:
            f_csv = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            f_csv.writeheader()
            f_csv.writerows(data)
        print("end to write to " + file)

    def write_header(self, file, data):
        """First write: write the column headers + data."""
        if not data:
            return
        with open(file, 'w', newline='', encoding='utf-8-sig') as f:
            f_csv = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            f_csv.writeheader()
            f_csv.writerows(data)

    def write_row(self, file, data):
        """Append data to the file without writing the column headers again."""
        if not data:
            return
        with open(file, 'a', newline='', encoding='utf-8-sig') as f:
            f_csv = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            f_csv.writerows(data)

    def read_csv(self, file):
        print("begin to read " + file)
        with open(file, 'r', encoding='utf-8-sig') as f:
            data = csv.DictReader(f)
            result = list(data)
        print("end to read " + file)
        return result

    def get_provinces(self):
        province_file = 'data/province.csv'
        if not os.path.exists(province_file):
            print("begin crawl province")
            provinces = self.parse_json('http://www.nmc.cn/f/rest/province')
            self.write_csv(province_file, provinces)
        else:
            provinces = self.read_csv(province_file)
        return provinces

    def get_cities(self):
        city_file = 'data/city.csv'
        if not os.path.exists(city_file):
            cities = list()
            for province in self.get_provinces():
                print(province['name'])
                url = province['url'].split('/')[-1].split('.')[0]
                cities.extend(self.parse_json('http://www.nmc.cn/f/rest/province/' + url))
            self.write_csv(city_file, cities)
            print("end crawl city")
        else:
            cities = self.read_csv(city_file)
        return cities

    def get_passed_weather(self, province):
        weather_passed_file = 'data/passed_weather_' + province + '.csv'
        if os.path.exists(weather_passed_file):
            return
        passed_weather = list()
        count = 0
        if province == 'ALL':
            print("begin crawl passed weather")
            for city in self.get_cities():
                print(city['province'] + ' ' + city['city'] + ' ' + city['code'])
                data = self.parse_json('http://www.nmc.cn/f/rest/passed/' + city['code'])
                if data:
                    count = count + 1
                    for item in data:
                        item['city_code'] = city['code']
                        item['province'] = city['province']
                        item['city_name'] = city['city']
                        item['city_index'] = str(count)
                    passed_weather.extend(data)
                    time.sleep(1)
                    if count % 50 == 0:
                        if count == 50:
                            self.write_header(weather_passed_file, passed_weather)
                        else:
                            self.write_row(weather_passed_file, passed_weather)
                        passed_weather = list()
            if passed_weather:
                if count <= 50:
                    self.write_header(weather_passed_file, passed_weather)
                else:
                    self.write_row(weather_passed_file, passed_weather)
            print("end crawl passed weather")
        else:
            print("begin crawl passed weather")
            select_city = filter(lambda x: x['province'] == province, self.get_cities())
            for city in select_city:
                print(city['province'] + ' ' + city['city'] + ' ' + city['code'])
                data = self.parse_json('http://www.nmc.cn/f/rest/passed/' + city['code'])
                if data:
                    count = count + 1
                    for item in data:
                        item['city_index'] = str(count)
                        item['city_code'] = city['code']
                        item['province'] = city['province']
                        item['city_name'] = city['city']
                    passed_weather.extend(data)
            self.write_csv(weather_passed_file, passed_weather)
            print("end crawl passed weather")

    def run(self, range='ALL'):
        self.get_passed_weather(range)


if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    Crawler().run('ALL')