#!/usr/bin/env bash
# Package and deploy Lambda functions to AWS.
# Usage: ./scripts/deploy_lambdas.sh [region]

set -euo pipefail

REGION="${1:-us-east-1}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LAMBDAS_DIR="$PROJECT_DIR/lambdas"
BUILD_DIR="$PROJECT_DIR/.build"

DOMAINS=("cloudwatch_ops" "log_ops" "ecs_ops" "ec2_ops")

echo "Deploying Lambda functions to $REGION..."

for domain in "${DOMAINS[@]}"; do
    echo ""
    echo "=== Packaging $domain ==="

    func_name="agenta-${domain//_/-}"
    src_dir="$LAMBDAS_DIR/$domain"
    pkg_dir="$BUILD_DIR/$domain"

    rm -rf "$pkg_dir"
    mkdir -p "$pkg_dir"

    # Install dependencies
    if [ -f "$src_dir/requirements.txt" ]; then
        pip install -r "$src_dir/requirements.txt" -t "$pkg_dir" --quiet --upgrade
    fi

    # Copy handler
    cp "$src_dir/handler.py" "$pkg_dir/"

    # Create zip
    pushd "$pkg_dir" > /dev/null
    zip -r "$BUILD_DIR/$domain.zip" . -q
    popd > /dev/null

    # Check if function exists
    if aws lambda get-function --function-name "$func_name" --region "$REGION" > /dev/null 2>&1; then
        echo "Updating existing function $func_name..."
        aws lambda update-function-code \
            --function-name "$func_name" \
            --zip-file "fileb://$BUILD_DIR/$domain.zip" \
            --region "$REGION" \
            --no-cli-pager
    else
        echo "Function $func_name does not exist. Create it first or use setup_gateway.sh."
        echo "Skipping deployment for $domain."
    fi

    echo "Done: $domain"
done

echo ""
echo "Lambda deployment complete."
