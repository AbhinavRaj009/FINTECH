# import requests

# API_KEY = "GYIZSNRIS9PYPPKC"  # apna API key yahan daalo
# symbol = "AAPL"               # sirf ek symbol test kar rahe hain

# url = f"https://www.alphavantage.co/query?function=TIME_SERIES_INTRADAY&symbol={symbol}&interval=5min&apikey={API_KEY}"

# response = requests.get(url)
# data = response.json()

# print(data)









import requests

# replace the "demo" apikey below with your own key from https://www.alphavantage.co/support/#api-key
url = 'https://www.alphavantage.co/query?function=TIME_SERIES_INTRADAY&symbol=IBM&interval=5min&apikey=GYIZSNRIS9PYPPKC'
r = requests.get(url)
data = r.json()

print(data)