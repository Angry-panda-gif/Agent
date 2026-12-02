from groq import Groq

client = Groq(api_key=os.environ["GROQ_API_KEY"]) # reads GROQ_API_KEY automatically

for m in client.models.list().data:
    print(m.id)