# Countries: name | ISO 3166 code | capital. Used for the Flag game, the Capital quiz and as the built-in list of places.
RAW = """Afghanistan|AF|Kabul
Albania|AL|Tirana
Algeria|DZ|Algiers
Andorra|AD|Andorra la Vella
Angola|AO|Luanda
Antigua and Barbuda|AG|Saint John's
Argentina|AR|Buenos Aires
Armenia|AM|Yerevan
Australia|AU|Canberra
Austria|AT|Vienna
Azerbaijan|AZ|Baku
Bahamas|BS|Nassau
Bahrain|BH|Manama
Bangladesh|BD|Dhaka
Barbados|BB|Bridgetown
Belarus|BY|Minsk
Belgium|BE|Brussels
Belize|BZ|Belmopan
Benin|BJ|Porto-Novo
Bhutan|BT|Thimphu
Bolivia|BO|Sucre
Bosnia and Herzegovina|BA|Sarajevo
Botswana|BW|Gaborone
Brazil|BR|Brasilia
Brunei|BN|Bandar Seri Begawan
Bulgaria|BG|Sofia
Burkina Faso|BF|Ouagadougou
Burundi|BI|Gitega
Cabo Verde|CV|Praia
Cambodia|KH|Phnom Penh
Cameroon|CM|Yaounde
Canada|CA|Ottawa
Central African Republic|CF|Bangui
Chad|TD|N'Djamena
Chile|CL|Santiago
China|CN|Beijing
Colombia|CO|Bogota
Comoros|KM|Moroni
Congo|CG|Brazzaville
Democratic Republic of the Congo|CD|Kinshasa
Costa Rica|CR|San Jose
Cote d'Ivoire|CI|Yamoussoukro
Croatia|HR|Zagreb
Cuba|CU|Havana
Cyprus|CY|Nicosia
Czechia|CZ|Prague
Denmark|DK|Copenhagen
Djibouti|DJ|Djibouti
Dominica|DM|Roseau
Dominican Republic|DO|Santo Domingo
Ecuador|EC|Quito
Egypt|EG|Cairo
El Salvador|SV|San Salvador
Equatorial Guinea|GQ|Malabo
Eritrea|ER|Asmara
Estonia|EE|Tallinn
Eswatini|SZ|Mbabane
Ethiopia|ET|Addis Ababa
Fiji|FJ|Suva
Finland|FI|Helsinki
France|FR|Paris
Gabon|GA|Libreville
Gambia|GM|Banjul
Georgia|GE|Tbilisi
Germany|DE|Berlin
Ghana|GH|Accra
Greece|GR|Athens
Grenada|GD|Saint George's
Guatemala|GT|Guatemala City
Guinea|GN|Conakry
Guinea-Bissau|GW|Bissau
Guyana|GY|Georgetown
Haiti|HT|Port-au-Prince
Honduras|HN|Tegucigalpa
Hungary|HU|Budapest
Iceland|IS|Reykjavik
India|IN|New Delhi
Indonesia|ID|Jakarta
Iran|IR|Tehran
Iraq|IQ|Baghdad
Ireland|IE|Dublin
Israel|IL|Jerusalem
Italy|IT|Rome
Jamaica|JM|Kingston
Japan|JP|Tokyo
Jordan|JO|Amman
Kazakhstan|KZ|Astana
Kenya|KE|Nairobi
Kiribati|KI|Tarawa
Kosovo|XK|Pristina
Kuwait|KW|Kuwait City
Kyrgyzstan|KG|Bishkek
Laos|LA|Vientiane
Latvia|LV|Riga
Lebanon|LB|Beirut
Lesotho|LS|Maseru
Liberia|LR|Monrovia
Libya|LY|Tripoli
Liechtenstein|LI|Vaduz
Lithuania|LT|Vilnius
Luxembourg|LU|Luxembourg
Madagascar|MG|Antananarivo
Malawi|MW|Lilongwe
Malaysia|MY|Kuala Lumpur
Maldives|MV|Male
Mali|ML|Bamako
Malta|MT|Valletta
Marshall Islands|MH|Majuro
Mauritania|MR|Nouakchott
Mauritius|MU|Port Louis
Mexico|MX|Mexico City
Micronesia|FM|Palikir
Moldova|MD|Chisinau
Monaco|MC|Monaco
Mongolia|MN|Ulaanbaatar
Montenegro|ME|Podgorica
Morocco|MA|Rabat
Mozambique|MZ|Maputo
Myanmar|MM|Naypyidaw
Namibia|NA|Windhoek
Nauru|NR|Yaren
Nepal|NP|Kathmandu
Netherlands|NL|Amsterdam
New Zealand|NZ|Wellington
Nicaragua|NI|Managua
Niger|NE|Niamey
Nigeria|NG|Abuja
North Korea|KP|Pyongyang
North Macedonia|MK|Skopje
Norway|NO|Oslo
Oman|OM|Muscat
Pakistan|PK|Islamabad
Palau|PW|Ngerulmud
Palestine|PS|Ramallah
Panama|PA|Panama City
Papua New Guinea|PG|Port Moresby
Paraguay|PY|Asuncion
Peru|PE|Lima
Philippines|PH|Manila
Poland|PL|Warsaw
Portugal|PT|Lisbon
Qatar|QA|Doha
Romania|RO|Bucharest
Russia|RU|Moscow
Rwanda|RW|Kigali
Saint Kitts and Nevis|KN|Basseterre
Saint Lucia|LC|Castries
Saint Vincent and the Grenadines|VC|Kingstown
Samoa|WS|Apia
San Marino|SM|San Marino
Sao Tome and Principe|ST|Sao Tome
Saudi Arabia|SA|Riyadh
Senegal|SN|Dakar
Serbia|RS|Belgrade
Seychelles|SC|Victoria
Sierra Leone|SL|Freetown
Singapore|SG|Singapore
Slovakia|SK|Bratislava
Slovenia|SI|Ljubljana
Solomon Islands|SB|Honiara
Somalia|SO|Mogadishu
South Africa|ZA|Pretoria
South Korea|KR|Seoul
South Sudan|SS|Juba
Spain|ES|Madrid
Sri Lanka|LK|Sri Jayawardenepura Kotte
Sudan|SD|Khartoum
Suriname|SR|Paramaribo
Sweden|SE|Stockholm
Switzerland|CH|Bern
Syria|SY|Damascus
Taiwan|TW|Taipei
Tajikistan|TJ|Dushanbe
Tanzania|TZ|Dodoma
Thailand|TH|Bangkok
Timor-Leste|TL|Dili
Togo|TG|Lome
Tonga|TO|Nukualofa
Trinidad and Tobago|TT|Port of Spain
Tunisia|TN|Tunis
Turkey|TR|Ankara
Turkmenistan|TM|Ashgabat
Tuvalu|TV|Funafuti
Uganda|UG|Kampala
Ukraine|UA|Kyiv
United Arab Emirates|AE|Abu Dhabi
United Kingdom|GB|London
United States|US|Washington, D.C.
Uruguay|UY|Montevideo
Uzbekistan|UZ|Tashkent
Vanuatu|VU|Port Vila
Vatican City|VA|Vatican City
Venezuela|VE|Caracas
Vietnam|VN|Hanoi
Yemen|YE|Sana'a
Zambia|ZM|Lusaka
Zimbabwe|ZW|Harare"""

# other accepted answers: alias -> country name
ALIASES = {
    "usa": "United States", "us": "United States", "america": "United States", "united states of america": "United States",
    "uk": "United Kingdom", "britain": "United Kingdom", "great britain": "United Kingdom", "england": "United Kingdom",
    "uae": "United Arab Emirates", "ivory coast": "Cote d'Ivoire", "czech republic": "Czechia", "burma": "Myanmar",
    "swaziland": "Eswatini", "cape verde": "Cabo Verde", "east timor": "Timor-Leste", "macedonia": "North Macedonia",
    "drc": "Democratic Republic of the Congo", "dr congo": "Democratic Republic of the Congo", "holland": "Netherlands",
    "turkiye": "Turkey", "russian federation": "Russia", "the gambia": "Gambia", "the bahamas": "Bahamas",
    "republic of the congo": "Congo", "vatican": "Vatican City", "korea": "South Korea", "micronesia, federated states of": "Micronesia",
}
# other accepted capitals: alias -> country name
CAP_ALIASES = {"colombo": "Sri Lanka", "kotte": "Sri Lanka", "sri jayawardenepura": "Sri Lanka", "washington": "United States",
               "washington dc": "United States", "kiev": "Ukraine", "peking": "China", "rangoon": "Myanmar", "nay pyi taw": "Myanmar",
               "nur-sultan": "Kazakhstan", "bogota d c": "Colombia", "yaounde": "Cameroon", "new delhi": "India", "delhi": "India"}

COUNTRIES = []
for line in RAW.splitlines():
    n, iso, cap = line.split("|")
    COUNTRIES.append({"name": n, "iso": iso, "capital": cap})
