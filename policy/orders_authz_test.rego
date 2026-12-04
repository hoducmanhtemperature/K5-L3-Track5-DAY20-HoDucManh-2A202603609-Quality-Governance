package orders_authz

import rego.v1

principal := {"principal_id":"agent_n", "role":"agent", "region":"NORTH"}
request := {"principal_id":"agent_n", "action":"read", "resource":"orders_agent", "region":"NORTH"}

test_allow if {
    allow with input as {"principal":principal, "request":request}
}

test_unknown if {
    reason == "UNKNOWN_PRINCIPAL" with input as {"request":request}
}

test_deny_role if {
    p := object.union(principal, {"role":"analyst"})
    reason == "ROLE_DENIED" with input as {"principal":p, "request":request}
}

test_deny_write if {
    req := object.union(request, {"action":"write"})
    reason == "ACTION_DENIED" with input as {"principal":principal, "request":req}
}

test_deny_resource if {
    req := object.union(request, {"resource":"customers"})
    reason == "RESOURCE_DENIED" with input as {"principal":principal, "request":req}
}

test_deny_other_region if {
    req := object.union(request, {"region":"CENTRAL"})
    reason == "REGION_DENIED" with input as {"principal":principal, "request":req}
}
