pipeline {
  agent any

  triggers {
    pollSCM('H/2 * * * *')
  }

  environment {
    DOCKERHUB_USER = 'boodaci'
    IMAGE_TAG      = "1.0.${BUILD_NUMBER}"
  }

  stages {
    stage('Checkout') {
      steps {
        checkout scm
      }
    }

    stage('Test') {
      steps {
        sh '''
          for svc in ticket-service validation-service; do
            python3 -m venv /tmp/venv-$svc
            /tmp/venv-$svc/bin/pip install -q -r services/$svc/requirements.txt -r services/$svc/requirements-dev.txt
            cd services/$svc
            /tmp/venv-$svc/bin/python -m pytest -v || exit 1
            cd ../..
          done
        '''
      }
    }

    stage('Build Images') {
      steps {
        sh '''
          docker build -t $DOCKERHUB_USER/transit-ticket-service:$IMAGE_TAG     services/ticket-service
          docker build -t $DOCKERHUB_USER/transit-validation-service:$IMAGE_TAG services/validation-service
        '''
      }
    }

    stage('Push Images') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                          usernameVariable: 'USER', passwordVariable: 'TOKEN')]) {
          sh '''
            echo "$TOKEN" | docker login -u "$USER" --password-stdin
            docker push $DOCKERHUB_USER/transit-ticket-service:$IMAGE_TAG
            docker push $DOCKERHUB_USER/transit-validation-service:$IMAGE_TAG
          '''
        }
      }
    }

    stage('Deploy') {
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-ci', variable: 'KUBECONFIG')]) {
          sh '''
            sudo -u yanisayouz minikube image load $DOCKERHUB_USER/transit-ticket-service:$IMAGE_TAG
            sudo -u yanisayouz minikube image load $DOCKERHUB_USER/transit-validation-service:$IMAGE_TAG
            mkdir -p ready
            for f in k8s/*.yaml; do
              sed -e "s/DOCKERHUB_USER/$DOCKERHUB_USER/g" -e "s/IMAGE_TAG/$IMAGE_TAG/g" $f > ready/$(basename $f)
            done
            kubectl apply -f ready/
            kubectl -n transit rollout status deployment/mysql --timeout=300s
            kubectl -n transit rollout status deployment/ticket-service --timeout=300s
            kubectl -n transit rollout status deployment/validation-service --timeout=300s
          '''
        }
      }
    }

    stage('Verify') {
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-ci', variable: 'KUBECONFIG')]) {
          sh '''
            NODE=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[0].address}')
            curl -sf http://$NODE:30080/health
            curl -sf http://$NODE:30081/health
            bash scripts/smoke.sh http://$NODE:30080 http://$NODE:30081
          '''
        }
      }
    }
  }
}