import redis


def initialize(db=0):
    try:
        connection = redis.Redis(host='localhost', port=6379, db=db)

        connection.ping()
        print("Connected to Redis")

        return connection
    except Exception as e:
        print("Error connecting to Redis:", e)
        return None
