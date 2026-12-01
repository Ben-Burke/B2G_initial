curl -i -X POST "https://api-svt.health.gov.au/authentication/v2/oauth2/access-tokens" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -H "X-Correlation-Id: $(uuidgen)" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=test" \
  --data-urlencode "client_secret=test"