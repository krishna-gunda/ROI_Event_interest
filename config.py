def redis_connection():
    return {
        'redis_host' : 'localhost',
        'redis_port' : 6379,
        'redis_key'  : 'camera_details'
    }

def rabbitmq_connection():
    return {
        'host'          : 'localhost',
        'port'          : 5672,
        'username'      : 'guest',
        'password'      : 'guest',
        'exchange'      : 'camera_exchange',
        'exchange_type' : 'direct'
    }