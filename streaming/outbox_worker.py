"""At-least-once producer. Envelope event_id enables downstream deduplication."""
import json,os,time
from kafka import KafkaProducer
from sqlalchemy import select
from app.schema import SessionLocal,Outbox
BOOTSTRAP=os.getenv('KAFKA_BOOTSTRAP','kafka:9092')
TOPIC=os.getenv('KAFKA_TOPIC','telcosmart.events')
def main():
    while True:
        producer=None
        try:
            producer=KafkaProducer(bootstrap_servers=BOOTSTRAP,acks='all',retries=10,value_serializer=lambda x:json.dumps(x,ensure_ascii=False).encode())
            while True:
                with SessionLocal() as db:
                    events=db.scalars(select(Outbox).where(Outbox.published==False).order_by(Outbox.created_at).limit(100).with_for_update(skip_locked=True)).all()
                    for event in events:
                        envelope={'event_id':event.id,'type':event.event_type,'created_at':event.created_at,'payload':event.payload}
                        producer.send(TOPIC,key=event.id.encode(),value=envelope).get(timeout=30)
                        event.published=True
                    db.commit()
                time.sleep(2)
        except Exception as e:
            print('Publication reportée:',str(e),flush=True)
            time.sleep(5)
        finally:
            if producer:producer.close(timeout=3)
if __name__=='__main__':main()
