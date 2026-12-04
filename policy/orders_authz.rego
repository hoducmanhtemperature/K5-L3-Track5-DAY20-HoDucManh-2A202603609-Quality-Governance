package orders_authz

import rego.v1

default allow := false
default reason := "TODO S3: orders_authz"

allow if {
    # TODO S3: replace the deny guard with checks on the trusted principal and request.
    false
}

# TODO S3: return the policy reason in precedence order.
# TODO S3: expose the trusted principal region only for an allowed decision.
