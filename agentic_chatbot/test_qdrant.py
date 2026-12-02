from vectorstore import client

collections = client.get_collections()

print("Connected to Qdrant Cloud!")
print(collections)