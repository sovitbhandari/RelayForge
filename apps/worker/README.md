# RelayForge worker

Runs the Temporal support investigation workflow and the PostgreSQL outbox dispatcher.

The worker uses the least-privilege application database role and sets tenant context inside each activity. Nondeterministic I/O stays in activities. Local Temporal is a development server.
