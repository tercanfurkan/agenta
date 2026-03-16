#!/usr/bin/env bash
# One-time Gateway + Cognito setup.
# Usage: ./scripts/setup_gateway.sh [region]

set -euo pipefail

REGION="${1:-us-east-1}"

echo "Setting up AgentCore Gateway in $REGION..."
echo ""
echo "This will:"
echo "  1. Deploy Lambda functions"
echo "  2. Create Cognito user pool and app client"
echo "  3. Create AgentCore Gateway with Lambda targets"
echo ""

# Deploy lambdas first
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
bash "$SCRIPT_DIR/deploy_lambdas.sh" "$REGION"

# Run gateway setup
echo ""
echo "=== Provisioning Gateway ==="
python -m agenta.gateway.setup

echo ""
echo "Setup complete. Set the following environment variables:"
echo "  AGENTA_GATEWAY_URL=<gateway_url from output>"
echo "  AGENTA_GATEWAY_CLIENT_ID=<client_id from output>"
echo "  AGENTA_GATEWAY_CLIENT_SECRET=<client_secret from output>"
echo "  AGENTA_GATEWAY_DISCOVERY_URL=<discovery_url from output>"
