pipeline {
    agent any
    environment {
        DOCKER_USERNAME = credentials('dockerhub-username')
        DOCKER_PASSWORD = credentials('dockerhub-password')
        IMAGE_TAG       = "${env.BUILD_NUMBER}"
        AWS_EC2_IP      = credentials('aws-ec2-ip')
        AWS_EC2_USER    = 'ubuntu'
        SSH_KEY_ID      = 'aws-ec2-ssh-key'
    }
    stages {
        stage('Checkout') {
            steps {
                echo 'Checking out source code...'
                checkout scm
            }
        }
        stage('Validate') {
            steps {
                sh 'docker compose config --quiet && echo docker-compose valid'
            }
        }
        stage('Build Images') {
            parallel {
                stage('Build Payment Service') {
                    steps {
                        sh """
                            docker build -t ${DOCKER_USERNAME}/payment-service:${IMAGE_TAG} \\
                                         -t ${DOCKER_USERNAME}/payment-service:latest \\
                                         ./payment-service
                        """
                    }
                }
                stage('Build GUI') {
                    steps {
                        sh """
                            docker build -t ${DOCKER_USERNAME}/payflow-gui:${IMAGE_TAG} \\
                                         -t ${DOCKER_USERNAME}/payflow-gui:latest \\
                                         ./gui
                        """
                    }
                }
            }
        }
        stage('Smoke Test') {
            steps {
                sh """
                    docker compose up -d mongodb payment-service
                    sleep 40
                    curl -f http://localhost:5000/health || (docker compose logs && exit 1)
                    docker compose down -v
                """
            }
        }
        stage('Push to DockerHub') {
            steps {
                sh """
                    echo ${DOCKER_PASSWORD} | docker login -u ${DOCKER_USERNAME} --password-stdin
                    docker push ${DOCKER_USERNAME}/payment-service:${IMAGE_TAG}
                    docker push ${DOCKER_USERNAME}/payment-service:latest
                    docker push ${DOCKER_USERNAME}/payflow-gui:${IMAGE_TAG}
                    docker push ${DOCKER_USERNAME}/payflow-gui:latest
                    docker logout
                """
            }
        }
        stage('Deploy to AWS EC2') {
            steps {
                sshagent(credentials: [SSH_KEY_ID]) {
                    sh """
                        scp -o StrictHostKeyChecking=no docker-compose.yml ${AWS_EC2_USER}@${AWS_EC2_IP}:~/payflow/docker-compose.yml
                        ssh -o StrictHostKeyChecking=no ${AWS_EC2_USER}@${AWS_EC2_IP} '
                            cd ~/payflow
                            echo ${DOCKER_PASSWORD} | docker login -u ${DOCKER_USERNAME} --password-stdin
                            docker compose pull
                            docker compose up -d --remove-orphans
                            docker logout
                            docker image prune -f
                            docker compose ps
                        '
                    """
                }
            }
        }
        stage('Verify') {
            steps {
                sshagent(credentials: [SSH_KEY_ID]) {
                    sh """
                        sleep 30
                        ssh -o StrictHostKeyChecking=no ${AWS_EC2_USER}@${AWS_EC2_IP} '
                            curl -f http://localhost:5000/health && echo API OK
                            curl -f http://localhost:3500/health && echo GUI OK
                        '
                    """
                }
            }
        }
    }
    post {
        failure { sh 'docker compose down -v || true' }
        always  { sh 'docker compose down -v || true'; cleanWs() }
    }
}
