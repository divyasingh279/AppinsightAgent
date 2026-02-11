#!/bin/bash
# Deploy the RCA Agent to Azure Container Apps or Kubernetes

set -e

echo "=== RCA Agent Deployment Script ==="
echo ""

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed"
    exit 1
fi

# Build Docker image
IMAGE_NAME=${IMAGE_NAME:-"appinsight-agent"}
IMAGE_TAG=${IMAGE_TAG:-"latest"}

echo "Building Docker image: $IMAGE_NAME:$IMAGE_TAG"
docker build -t $IMAGE_NAME:$IMAGE_TAG .

echo "Docker image built successfully!"
echo ""

# Deployment options
echo "Deployment options:"
echo "1. Push to Docker registry"
echo "2. Deploy to Azure Container Apps"
echo "3. Deploy to Kubernetes"
echo ""

read -p "Select deployment option (1-3): " DEPLOY_OPTION

case $DEPLOY_OPTION in
    1)
        read -p "Enter Docker registry URL: " REGISTRY_URL
        FULL_IMAGE_NAME="$REGISTRY_URL/$IMAGE_NAME:$IMAGE_TAG"
        
        echo "Tagging image: $FULL_IMAGE_NAME"
        docker tag $IMAGE_NAME:$IMAGE_TAG $FULL_IMAGE_NAME
        
        echo "Pushing to registry..."
        docker push $FULL_IMAGE_NAME
        
        echo "Image pushed successfully: $FULL_IMAGE_NAME"
        ;;
    2)
        echo "Azure Container Apps deployment..."
        echo "Please ensure Azure CLI is installed and you're logged in"
        
        read -p "Enter resource group name: " RESOURCE_GROUP
        read -p "Enter container app name: " APP_NAME
        read -p "Enter Azure Container Registry name: " ACR_NAME
        
        # Tag and push to ACR
        ACR_LOGIN_SERVER="$ACR_NAME.azurecr.io"
        FULL_IMAGE_NAME="$ACR_LOGIN_SERVER/$IMAGE_NAME:$IMAGE_TAG"
        
        echo "Logging into ACR..."
        az acr login --name $ACR_NAME
        
        echo "Tagging and pushing image..."
        docker tag $IMAGE_NAME:$IMAGE_TAG $FULL_IMAGE_NAME
        docker push $FULL_IMAGE_NAME
        
        echo "Creating/updating Container App..."
        az containerapp create \
            --name $APP_NAME \
            --resource-group $RESOURCE_GROUP \
            --image $FULL_IMAGE_NAME \
            --environment-variables \
                AZURE_WORKSPACE_ID=secretref:azure-workspace-id \
                AZURE_TENANT_ID=secretref:azure-tenant-id \
                AZURE_CLIENT_ID=secretref:azure-client-id \
                AZURE_CLIENT_SECRET=secretref:azure-client-secret \
                ANTHROPIC_API_KEY=secretref:anthropic-api-key \
            --ingress external \
            --target-port 8000
        
        echo "Deployment complete!"
        ;;
    3)
        echo "Kubernetes deployment..."
        
        if ! command -v kubectl &> /dev/null; then
            echo "Error: kubectl is not installed"
            exit 1
        fi
        
        read -p "Enter Kubernetes namespace: " K8S_NAMESPACE
        
        # Create namespace if it doesn't exist
        kubectl create namespace $K8S_NAMESPACE --dry-run=client -o yaml | kubectl apply -f -
        
        # Apply Kubernetes manifests (assumes they exist in k8s/ directory)
        if [ -d "k8s" ]; then
            kubectl apply -f k8s/ -n $K8S_NAMESPACE
            echo "Deployment complete!"
        else
            echo "Error: k8s/ directory not found"
            echo "Please create Kubernetes manifests in k8s/ directory"
            exit 1
        fi
        ;;
    *)
        echo "Invalid option"
        exit 1
        ;;
esac

echo ""
echo "Deployment completed successfully!"
