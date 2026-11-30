# Database Connection Troubleshooting

## Database connection timeout
A database connection timeout occurs when the application cannot
establish a connection within the configured time.

Possible causes:
- Database server is unavailable
- Network connectivity issue
- Incorrect database host or port
- Firewall blocking database traffic

Troubleshooting:
1. Verify the database server is running.
2. Check database host and port.
3. Test network connectivity.
4. Review connection timeout settings.
5. Check database logs.

## Connection pool exhausted
Connection pool exhaustion happens when all available database
connections are busy or not released.

Possible causes:
- Connection leaks
- Too many concurrent requests
- Pool size too small
- Slow database queries

Troubleshooting:
1. Inspect active database connections.
2. Ensure connections are closed after use.
3. Review connection pool size.
4. Identify slow queries.
5. Check application concurrency.