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

---

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json @- -w '\n' <<'EOF'
{"id": 11, "message": "I don't recognize this transaction."}
EOF
```

- Rules: general
- LLM: fraud

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":12,"message":"My bank statement shows payments I never authorized."}' -w '\n'
```

- Rules: general
- LLM: fraud

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":13,"message":"Someone is using my debit card without permission."}' -w '\n'
```

- Rules: general
- LLM: fraud

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":14,"message":"I bought one product but was charged for two."}' -w '\n'
```

- Rules: general
- LLM: billing

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":15,"message":"I was charged more than the advertised price."}' -w '\n'
```

- Rules: general
- LLM: billing

```bash
curl -sS --fail-with-body "http://localhost:8000/tickets/classify" \
  --json '{"id":16,"message":"I cannot log in after resetting my password."}' -w '\n'
```

- Rules: general
- LLM: technical
