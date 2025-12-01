import os
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
import certifi
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../','.env'))
uri = os.getenv("MONGODB_URI")

# Create a new client and connect to the server
client = MongoClient(
    uri, 
    server_api=ServerApi('1'), 
    tlsCAFile=certifi.where() #certificado SSL
    )

# Send a ping to confirm a successful connection
def test_connection():
    try:
        client.admin.command('ping')
        print("Pinged your deployment. You successfully connected to MongoDB!")
        return True
    except Exception as e:
        print(e)
        return False

# Si ejecutamos este script directamente, probamos la conexión.
if __name__ == "__main__":
    test_connection()
