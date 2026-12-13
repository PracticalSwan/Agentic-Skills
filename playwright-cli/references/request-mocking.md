# Request Mocking

Intercept, mock, modify, and block network requests.

## CLI Route Commands

```bash
# Mock with custom status
playwright-cli route "**/*.jpg" --status=404

# Mock with JSON body
playwright-cli route "**/api/users" --body='[{"id":1,"name":"Alice"}]' --content-type=application/json

# Mock with custom headers
playwright-cli route "**/api/data" --body='{"ok":true}' --header="X-Custom: value"

# Mock from a file; content type follows the file extension
playwright-cli route "**/api/users" --body-file=users.json

# Remove headers from requests
playwright-cli route "**/*" --remove-header=cookie,authorization

# Abort requests, optionally with an error code
playwright-cli route "**/analytics/**" --abort
playwright-cli route "**/api/slow" --abort=timedout

# Handle one resource type; other requests continue
playwright-cli route "**/api/**" --resource-type=fetch --status=500

# Add Access-Control-Allow-Origin to a mocked or real response
playwright-cli route "https://api.example.com/**" --allow-origin="*"

# Use a response from another URL
playwright-cli route "https://cdn.example.com/app.js" --upstream=http://localhost:3000/app.js

# List active routes
playwright-cli route-list

# Remove a route or all routes
playwright-cli unroute "**/*.jpg"
playwright-cli unroute
```

`route-list` includes route hit counts and the last error. Abort error codes are
`failed` (the default), `aborted`, `accessdenied`, `addressunreachable`,
`blockedbyclient`, `blockedbyresponse`, `connectionaborted`,
`connectionclosed`, `connectionfailed`, `connectionrefused`, `connectionreset`,
`internetdisconnected`, `namenotresolved`, and `timedout`. Resource types include
`document`, `stylesheet`, `image`, `media`, `font`, `script`, `texttrack`, `xhr`,
`fetch`, `eventsource`, `manifest`, `beacon`, `ping`, `cspreport`, and `other`.
The `--abort`, `--body`, `--body-file`, and `--upstream` options are mutually
exclusive.

## URL Patterns

```
**/api/users           - Exact path match
**/api/*/details       - Wildcard in path
**/*.{png,jpg,jpeg}    - Match file extensions
**/search?q=*          - Match query parameters
```

## Advanced Mocking with run-code

For conditional responses, request body inspection, response modification, or delays:

### Conditional Response Based on Request

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/login', route => {
    const body = route.request().postDataJSON();
    if (body.username === 'admin') {
      route.fulfill({ body: JSON.stringify({ token: 'mock-token' }) });
    } else {
      route.fulfill({ status: 401, body: JSON.stringify({ error: 'Invalid' }) });
    }
  });
}"
```

### Modify Real Response

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/user', async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.isPremium = true;
    await route.fulfill({ response, json });
  });
}"
```

### Simulate Network Failures

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/offline', route => route.abort('internetdisconnected'));
}"
# Options: connectionrefused, timedout, connectionreset, internetdisconnected
```

### Delayed Response

```bash
playwright-cli run-code "async page => {
  await page.route('**/api/slow', async route => {
    await new Promise(r => setTimeout(r, 3000));
    route.fulfill({ body: JSON.stringify({ data: 'loaded' }) });
  });
}"
```
