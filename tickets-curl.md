```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":1,"message":"Someone stole my credit card"}' -w '\n'
- Rules: fraud
- LLM: fraud

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":2,"message":"My card was stolen yesterday"}' -w '\n'
- Rules: general
- LLM: fraud

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":3,"message":"There are purchases I never made"}' -w '\n'
- Rules: general
- LLM: billing

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":4,"message":"I was charged twice"}' -w '\n'
- Rules: billing
- LLM: billing

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":5,"message":"You billed me two times"}' -w '\n'
- Rules: general
- LLM: billing

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":6,"message":"My application crashes"}' -w '\n'
- Rules: technical
- LLM: technical

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":7,"message":"The app closes every time I open it"}' -w '\n'
- Rules: general
- LLM: technical

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":8,"message":"I forgot my login password"}' -w '\n'
- Rules: general
- LLM: technical

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":9,"message":"How can I update my address?"}' -w '\n'
- Rules: general
- LLM: general

curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":10,"message":"What are your opening hours?"}' -w '\n'
- Rules: general
- LLM: general
```
