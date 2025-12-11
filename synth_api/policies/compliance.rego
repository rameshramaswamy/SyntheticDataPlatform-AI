
package synth.compliance

default allow = false

# Allow if user tier allows the model AND license is compatible
allow {
    valid_tier
    valid_license
}

# Tier Logic
valid_tier {
    input.user.tier == "enterprise"
}
valid_tier {
    input.user.tier == "free"
    input.request.model == "llama-3-8b"
}

# License Logic
valid_license {
    input.request.intent == "research"
}
valid_license {
    input.request.intent == "commercial"
    input.model_meta.license == "apache-2.0"
}
