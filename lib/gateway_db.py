class SpyConnection:
    def __init__(self, connection):
        self.connection = connection
        self.calls = []

    def execute(self, query, parameters):
        self.calls.append((query, tuple(parameters)))
        return self.connection.execute(query, parameters)
