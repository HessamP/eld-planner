"""
Embedded geocoder using US city coordinate database.
No external API needed - works offline.
"""
import math
import re
from typing import Optional, Tuple

# Major US cities with coordinates (lat, lon)
US_CITIES = {
    # Alabama
    "birmingham al": (33.5186, -86.8104), "montgomery al": (32.3792, -86.3077),
    "huntsville al": (34.7304, -86.5861), "mobile al": (30.6954, -88.0399),
    # Alaska
    "anchorage ak": (61.2181, -149.9003), "fairbanks ak": (64.8378, -147.7164),
    # Arizona
    "phoenix az": (33.4484, -112.0740), "tucson az": (32.2226, -110.9747),
    "scottsdale az": (33.4942, -111.9261), "mesa az": (33.4152, -111.8315),
    "chandler az": (33.3062, -111.8413), "tempe az": (33.4255, -111.9400),
    "flagstaff az": (35.1983, -111.6513),
    # Arkansas
    "little rock ar": (34.7465, -92.2896), "fayetteville ar": (36.0626, -94.1574),
    # California
    "los angeles ca": (34.0522, -118.2437), "san francisco ca": (37.7749, -122.4194),
    "san diego ca": (32.7157, -117.1611), "san jose ca": (37.3382, -121.8863),
    "sacramento ca": (38.5816, -121.4944), "fresno ca": (36.7378, -119.7871),
    "long beach ca": (33.7701, -118.1937), "oakland ca": (37.8044, -122.2712),
    "bakersfield ca": (35.3733, -119.0187), "anaheim ca": (33.8366, -117.9143),
    "stockton ca": (37.9577, -121.2908), "riverside ca": (33.9806, -117.3755),
    "irvine ca": (33.6846, -117.8265), "fremont ca": (37.5485, -121.9886),
    "san bernardino ca": (34.1083, -117.2898), "modesto ca": (37.6391, -120.9969),
    # Colorado
    "denver co": (39.7392, -104.9903), "colorado springs co": (38.8339, -104.8214),
    "aurora co": (39.7294, -104.8319), "fort collins co": (40.5853, -105.0844),
    "boulder co": (40.0150, -105.2705), "pueblo co": (38.2544, -104.6091),
    # Connecticut
    "bridgeport ct": (41.1865, -73.1952), "new haven ct": (41.3082, -72.9282),
    "hartford ct": (41.7658, -72.6851), "stamford ct": (41.0534, -73.5387),
    # Delaware
    "wilmington de": (39.7447, -75.5484), "dover de": (39.1582, -75.5244),
    # Florida
    "jacksonville fl": (30.3322, -81.6557), "miami fl": (25.7617, -80.1918),
    "tampa fl": (27.9506, -82.4572), "orlando fl": (28.5383, -81.3792),
    "st. petersburg fl": (27.7706, -82.6796), "st petersburg fl": (27.7706, -82.6796),
    "hialeah fl": (25.8576, -80.2781), "tallahassee fl": (30.4518, -84.2807),
    "fort lauderdale fl": (26.1224, -80.1373), "fort myers fl": (26.6406, -81.8723),
    "gainesville fl": (29.6516, -82.3248), "pensacola fl": (30.4213, -87.2169),
    "sarasota fl": (27.3364, -82.5307), "daytona beach fl": (29.2108, -81.0228),
    # Georgia
    "atlanta ga": (33.7490, -84.3880), "augusta ga": (33.4735, -82.0105),
    "columbus ga": (32.4610, -84.9877), "savannah ga": (32.0835, -81.0998),
    "athens ga": (33.9519, -83.3576), "macon ga": (32.8407, -83.6324),
    # Idaho
    "boise id": (43.6150, -116.2023), "nampa id": (43.5407, -116.5635),
    # Illinois
    "chicago il": (41.8781, -87.6298), "aurora il": (41.7606, -88.3201),
    "rockford il": (42.2711, -89.0940), "joliet il": (41.5250, -88.0817),
    "naperville il": (41.7508, -88.1535), "springfield il": (39.7817, -89.6501),
    "peoria il": (40.6936, -89.5890),
    # Indiana
    "indianapolis in": (39.7684, -86.1581), "fort wayne in": (41.0793, -85.1394),
    "evansville in": (37.9716, -87.5711), "south bend in": (41.6764, -86.2520),
    "gary in": (41.5934, -87.3464), "hammond in": (41.5836, -87.5000),
    # Iowa
    "des moines ia": (41.5868, -93.6250), "cedar rapids ia": (41.9779, -91.6656),
    "davenport ia": (41.5236, -90.5776), "sioux city ia": (42.4999, -96.4003),
    # Kansas
    "wichita ks": (37.6872, -97.3301), "overland park ks": (38.9822, -94.6708),
    "kansas city ks": (39.1142, -94.6275), "topeka ks": (39.0558, -95.6890),
    # Kentucky
    "louisville ky": (38.2527, -85.7585), "lexington ky": (38.0406, -84.5037),
    "bowling green ky": (36.9685, -86.4808), "owensboro ky": (37.7719, -87.1111),
    # Louisiana
    "new orleans la": (29.9511, -90.0715), "baton rouge la": (30.4515, -91.1871),
    "shreveport la": (32.5252, -93.7502), "lafayette la": (30.2241, -92.0198),
    "lake charles la": (30.2266, -93.2174),
    # Maine
    "portland me": (43.6591, -70.2568), "lewiston me": (44.1004, -70.2148),
    # Maryland
    "baltimore md": (39.2904, -76.6122), "silver spring md": (38.9959, -77.0282),
    "frederick md": (39.4143, -77.4105), "annapolis md": (38.9784, -76.4922),
    # Massachusetts
    "boston ma": (42.3601, -71.0589), "worcester ma": (42.2626, -71.8023),
    "springfield ma": (42.1015, -72.5898), "cambridge ma": (42.3736, -71.1097),
    "lowell ma": (42.6334, -71.3162),
    # Michigan
    "detroit mi": (42.3314, -83.0458), "grand rapids mi": (42.9634, -85.6681),
    "warren mi": (42.5145, -83.0146), "sterling heights mi": (42.5803, -83.0302),
    "lansing mi": (42.7335, -84.5467), "ann arbor mi": (42.2808, -83.7430),
    "flint mi": (43.0125, -83.6875), "dearborn mi": (42.3223, -83.1763),
    "livonia mi": (42.3684, -83.3527), "westland mi": (42.3242, -83.4002),
    "saginaw mi": (43.4195, -83.9508), "kalamazoo mi": (42.2917, -85.5872),
    # Minnesota
    "minneapolis mn": (44.9778, -93.2650), "st. paul mn": (44.9537, -93.0900),
    "st paul mn": (44.9537, -93.0900), "rochester mn": (44.0121, -92.4802),
    "duluth mn": (46.7867, -92.1005),
    # Mississippi
    "jackson ms": (32.2988, -90.1848), "gulfport ms": (30.3674, -89.0928),
    "biloxi ms": (30.3960, -88.8853),
    # Missouri
    "kansas city mo": (39.0997, -94.5786), "st. louis mo": (38.6270, -90.1994),
    "st louis mo": (38.6270, -90.1994), "springfield mo": (37.2090, -93.2923),
    "columbia mo": (38.9517, -92.3341), "independence mo": (39.0911, -94.4155),
    "joplin mo": (37.0842, -94.5133),
    # Montana
    "billings mt": (45.7833, -108.5007), "missoula mt": (46.8787, -114.0120),
    "great falls mt": (47.4941, -111.2833),
    # Nebraska
    "omaha ne": (41.2565, -95.9345), "lincoln ne": (40.8136, -96.7026),
    # Nevada
    "las vegas nv": (36.1699, -115.1398), "henderson nv": (36.0395, -114.9817),
    "reno nv": (39.5296, -119.8138), "north las vegas nv": (36.1989, -115.1175),
    # New Hampshire
    "manchester nh": (42.9956, -71.4548), "nashua nh": (42.7654, -71.4676),
    "concord nh": (43.2081, -71.5376),
    # New Jersey
    "newark nj": (40.7357, -74.1724), "jersey city nj": (40.7178, -74.0431),
    "paterson nj": (40.9168, -74.1719), "trenton nj": (40.2171, -74.7429),
    "camden nj": (39.9259, -75.1196), "atlantic city nj": (39.3643, -74.4229),
    # New Mexico
    "albuquerque nm": (35.0844, -106.6504), "las cruces nm": (32.3199, -106.7637),
    "rio rancho nm": (35.2328, -106.6630), "santa fe nm": (35.6870, -105.9378),
    # New York
    "new york ny": (40.7128, -74.0060), "new york city ny": (40.7128, -74.0060),
    "buffalo ny": (42.8864, -78.8784), "rochester ny": (43.1566, -77.6088),
    "yonkers ny": (40.9312, -73.8988), "syracuse ny": (43.0481, -76.1474),
    "albany ny": (42.6526, -73.7562), "brooklyn ny": (40.6782, -73.9442),
    # North Carolina
    "charlotte nc": (35.2271, -80.8431), "raleigh nc": (35.7796, -78.6382),
    "greensboro nc": (36.0726, -79.7920), "durham nc": (35.9940, -78.8986),
    "winston-salem nc": (36.0999, -80.2442), "fayetteville nc": (35.0527, -78.8784),
    "wilmington nc": (34.2104, -77.8868), "asheville nc": (35.5951, -82.5515),
    # North Dakota
    "fargo nd": (46.8772, -96.7898), "bismarck nd": (46.8083, -100.7837),
    # Ohio
    "columbus oh": (39.9612, -82.9988), "cleveland oh": (41.4993, -81.6944),
    "cincinnati oh": (39.1031, -84.5120), "toledo oh": (41.6528, -83.5379),
    "akron oh": (41.0814, -81.5190), "dayton oh": (39.7589, -84.1916),
    "youngstown oh": (41.0998, -80.6495),
    # Oklahoma
    "oklahoma city ok": (35.4676, -97.5164), "tulsa ok": (36.1540, -95.9928),
    "norman ok": (35.2226, -97.4395), "broken arrow ok": (36.0609, -95.7975),
    # Oregon
    "portland or": (45.5051, -122.6750), "eugene or": (44.0521, -123.0868),
    "salem or": (44.9429, -123.0351), "gresham or": (45.4990, -122.4302),
    # Pennsylvania
    "philadelphia pa": (39.9526, -75.1652), "pittsburgh pa": (40.4406, -79.9959),
    "allentown pa": (40.6084, -75.4902), "erie pa": (42.1292, -80.0851),
    "reading pa": (40.3356, -75.9269), "scranton pa": (41.4090, -75.6624),
    "harrisburg pa": (40.2732, -76.8867), "lancaster pa": (40.0379, -76.3055),
    # Rhode Island
    "providence ri": (41.8240, -71.4128),
    # South Carolina
    "columbia sc": (34.0007, -81.0348), "charleston sc": (32.7765, -79.9311),
    "north charleston sc": (32.8546, -79.9748), "greenville sc": (34.8526, -82.3940),
    # South Dakota
    "sioux falls sd": (43.5446, -96.7311), "rapid city sd": (44.0805, -103.2310),
    # Tennessee
    "memphis tn": (35.1495, -90.0490), "nashville tn": (36.1627, -86.7816),
    "knoxville tn": (35.9606, -83.9207), "chattanooga tn": (35.0456, -85.3097),
    "clarksville tn": (36.5298, -87.3595), "murfreesboro tn": (35.8456, -86.3903),
    # Texas
    "houston tx": (29.7604, -95.3698), "san antonio tx": (29.4241, -98.4936),
    "dallas tx": (32.7767, -96.7970), "austin tx": (30.2672, -97.7431),
    "fort worth tx": (32.7555, -97.3308), "el paso tx": (31.7619, -106.4850),
    "arlington tx": (32.7357, -97.1081), "corpus christi tx": (27.8006, -97.3964),
    "plano tx": (33.0198, -96.6989), "laredo tx": (27.5036, -99.5075),
    "lubbock tx": (33.5779, -101.8552), "garland tx": (32.9126, -96.6389),
    "irving tx": (32.8140, -96.9489), "amarillo tx": (35.2220, -101.8313),
    "grand prairie tx": (32.7460, -96.9978), "brownsville tx": (25.9017, -97.4975),
    "pasadena tx": (29.6911, -95.2091), "mcallen tx": (26.2034, -98.2300),
    "mesquite tx": (32.7668, -96.5992), "midland tx": (31.9973, -102.0779),
    "waco tx": (31.5493, -97.1467), "odessa tx": (31.8457, -102.3676),
    "abilene tx": (32.4487, -99.7331), "beaumont tx": (30.0860, -94.1018),
    # Utah
    "salt lake city ut": (40.7608, -111.8910), "west valley city ut": (40.6916, -112.0010),
    "provo ut": (40.2338, -111.6585), "west jordan ut": (40.6097, -111.9391),
    "st. george ut": (37.0965, -113.5684), "st george ut": (37.0965, -113.5684),
    # Vermont
    "burlington vt": (44.4759, -73.2121), "montpelier vt": (44.2601, -72.5754),
    # Virginia
    "virginia beach va": (36.8529, -75.9780), "norfolk va": (36.8508, -76.2859),
    "chesapeake va": (36.7682, -76.2875), "richmond va": (37.5407, -77.4360),
    "newport news va": (37.0871, -76.4730), "hampton va": (37.0299, -76.3452),
    "roanoke va": (37.2710, -79.9414), "alexandria va": (38.8048, -77.0469),
    "arlington va": (38.8816, -77.0910),
    # Washington
    "seattle wa": (47.6062, -122.3321), "spokane wa": (47.6588, -117.4260),
    "tacoma wa": (47.2529, -122.4443), "vancouver wa": (45.6387, -122.6615),
    "bellevue wa": (47.6101, -122.2015), "kent wa": (47.3809, -122.2348),
    "everett wa": (47.9790, -122.2021),
    # West Virginia
    "charleston wv": (38.3498, -81.6326), "huntington wv": (38.4193, -82.4452),
    # Wisconsin
    "milwaukee wi": (43.0389, -87.9065), "madison wi": (43.0731, -89.4012),
    "green bay wi": (44.5133, -88.0133), "kenosha wi": (42.5847, -87.8212),
    "racine wi": (42.7261, -87.7829), "appleton wi": (44.2619, -88.4154),
    # Wyoming
    "cheyenne wy": (41.1400, -104.8197), "casper wy": (42.8666, -106.3131),
    # DC
    "washington dc": (38.9072, -77.0369), "washington d.c.": (38.9072, -77.0369),
}


def _normalize(location: str) -> str:
    """Normalize location string for lookup."""
    s = location.lower().strip()
    # Remove punctuation except comma and dot
    s = re.sub(r'[^\w\s,.]', '', s)
    s = re.sub(r'\s+', ' ', s)
    return s


def geocode_location(location: str) -> Optional[Tuple[float, float]]:
    """
    Geocode a location using embedded city database.
    Returns (lat, lon) or None.
    """
    norm = _normalize(location)

    # Direct lookup
    if norm in US_CITIES:
        return US_CITIES[norm]

    # Try matching without state abbreviation
    for key, coords in US_CITIES.items():
        if norm in key or key in norm:
            return coords

    # Try just city name matching
    parts = norm.split(',')
    city_part = parts[0].strip()
    state_part = parts[1].strip() if len(parts) > 1 else ''

    for key, coords in US_CITIES.items():
        key_parts = key.split(' ')
        # Last 1-2 chars usually state abbrev
        if state_part and len(key_parts) >= 2:
            key_state = key_parts[-1]
            key_city = ' '.join(key_parts[:-1])
            if city_part == key_city and (not state_part or state_part[:2] == key_state[:2]):
                return coords

    # Fuzzy: just match city name
    for key, coords in US_CITIES.items():
        key_city = ' '.join(key.split(' ')[:-1])  # remove state
        if city_part and city_part == key_city:
            return coords

    return None


def haversine_miles(lat1, lon1, lat2, lon2) -> float:
    R = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def get_route(
    origin: Tuple[float, float],
    pickup: Tuple[float, float],
    dropoff: Tuple[float, float],
) -> dict:
    """
    Get route distances. Uses OSRM if available, falls back to haversine.
    """
    try:
        import requests
        coords = f"{origin[1]},{origin[0]};{pickup[1]},{pickup[0]};{dropoff[1]},{dropoff[0]}"
        resp = requests.get(
            f"https://router.project-osrm.org/route/v1/driving/{coords}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=8,
        )
        data = resp.json()
        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            legs = route["legs"]
            d1 = legs[0]["distance"] / 1609.344
            d2 = legs[1]["distance"] / 1609.344
            return {
                "success": True,
                "dist_to_pickup_miles": round(d1, 1),
                "dist_pickup_to_dropoff_miles": round(d2, 1),
                "total_miles": round(d1 + d2, 1),
                "geometry": route["geometry"],
                "source": "osrm",
            }
    except Exception as e:
        print(f"OSRM error: {e}")

    # Fallback
    d1 = haversine_miles(*origin, *pickup) * 1.3
    d2 = haversine_miles(*pickup, *dropoff) * 1.3
    return {
        "success": True,
        "dist_to_pickup_miles": round(d1, 1),
        "dist_pickup_to_dropoff_miles": round(d2, 1),
        "total_miles": round(d1 + d2, 1),
        "geometry": {
            "type": "LineString",
            "coordinates": [
                [origin[1], origin[0]],
                [pickup[1], pickup[0]],
                [dropoff[1], dropoff[0]],
            ],
        },
        "source": "haversine_estimate",
    }
