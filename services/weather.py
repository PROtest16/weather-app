import python_weather as pw

class Weather:
    def __init__(self, city = "Krasnoyarsk"):
        self.city = city

    async def get_weather(self):
        async with pw.Client() as client:
            result = await client.get(self.city)
        return result.temperature