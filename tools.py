import requests


def get_country_data(country_name):
    try:
        url = f"https://restcountries.com/v3.1/name/{country_name}"
        response = requests.get(url, timeout=10,verify=False)

        if response.status_code == 404:
            return {"error": f"Country '{country_name}' not found. Please check the spelling."}

        response.raise_for_status()
        data = response.json()

        if not data:
            return {"error": f"No data found for '{country_name}'."}

        return data[0]

    except requests.exceptions.Timeout:
        return {"error": "The country data service is taking too long. Please try again."}
    except requests.exceptions.ConnectionError:
        return {"error": "Could not connect to the country data service. Please try again later."}
    except requests.exceptions.RequestException:
        return {"error": "Something went wrong while fetching country data."}


def extract_fields(data, fields):
    field_map = {
        "capital": lambda d: d.get("capital", ["Unknown"])[0],
        "population": lambda d: d.get("population", "Unknown"),
        "area": lambda d: d.get("area", "Unknown"),
        "region": lambda d: d.get("region", "Unknown"),
        "subregion": lambda d: d.get("subregion", "Unknown"),
        "languages": lambda d: list(d.get("languages", {}).values()),
        "currencies": lambda d: [
            f"{v['name']} ({v.get('symbol', '')})"
            for v in d.get("currencies", {}).values()
        ],
        "timezones": lambda d: d.get("timezones", []),
        "flag": lambda d: d.get("flags", {}).get("png", ""),
        "borders": lambda d: d.get("borders", []),
        "continent": lambda d: d.get("continents", ["Unknown"])[0],
    }

    result = {"name": data.get("name", {}).get("common", "Unknown")}

    for field in fields:
        if field in field_map:
            result[field] = field_map[field](data)

    return result
