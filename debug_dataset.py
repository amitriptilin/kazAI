import json

with open("dataset.json", "r", encoding="utf-8") as file:
    dataset = json.load(file)

for item in dataset:
    if "запути мой пк" in item["text"]:
        print(item)