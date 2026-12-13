import pandas as pd
import time
from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic
import json

# Kafka Configuration 
bootstrap_servers = 'localhost:9092'
topic = 'anomaly-events'

# Function to Create Topic 
def create_topic_if_needed(bootstrap_servers, topic):
    """Checks if a topic exists and creates it if it doesn't."""
    admin_client = AdminClient({'bootstrap.servers': bootstrap_servers})
    topic_metadata = admin_client.list_topics(timeout=5)
    if topic in topic_metadata.topics:
        print(f"Topic '{topic}' already exists.")
        return
    print(f"Topic '{topic}' does not exist. Attempting to create it...")
    new_topic = NewTopic(topic, num_partitions=1, replication_factor=1)
    fs = admin_client.create_topics([new_topic])
    for topic_name, f in fs.items():
        try:
            f.result()
            print(f"Topic '{topic_name}' created successfully.")
        except Exception as e:
            print(f"Failed to create topic '{topic_name}': {e}")

create_topic_if_needed(bootstrap_servers, topic)
df = pd.read_csv("data/Event_occurrence_matrix.csv")
p = Producer({'bootstrap.servers': bootstrap_servers})

def delivery_report(err, msg):
    if err is not None:
        print(f"Delivery failed: {err}")

print("\nStarting producer...")

# convert the DataFrame to a list of dictionaries.

for event in df.to_dict(orient='records'):
    p.produce(topic, json.dumps(event).encode('utf-8'), callback=delivery_report)
    p.poll(0)
    time.sleep(0.5) # Simulate real-time arrival

print("\nAll events sent. Flushing producer...")
p.flush()
print("Producer finished.")