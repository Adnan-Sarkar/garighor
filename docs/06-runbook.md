# Operations Runbook

| Item    | Value                                                                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Project | GariGhor                                                                                                                                                                        |
| Version | 1.3                                                                                                                                                                             |
| Date    | 24 December 2026                                                                                                                                                                |
| Author  | Adnan Sarkar (trainee-30243)                                                                                                                                                    |
| Redmine | #659231, #659235, #659236, #659243                                                                                                                                              |
| Changes | **1.0:** Daily report steps<br>**1.1:** Platform operations and alerts added<br>**1.2:** Data check added to the PROD rebuild<br>**1.3:** Steps for a new AWS account completed |
| Status  | For client review                                                                                                                                                               |

This document explains how to operate GariGhor. All times are Dhaka time.

Each task has all the commands it needs. Commands run in Git Bash on the laptop, unless the step says "on the server".

Replace a word in `< >` with your own value, for example `<pod-name>`.

## Contents

- [1 Before you start](#1-before-you-start)
- [2 Start, stop and restart](#2-start-stop-and-restart)
- [3 Deploy](#3-deploy)
- [4 Roll back](#4-roll-back)
- [5 Rebuild](#5-rebuild)
- [6 Monitoring](#6-monitoring)
- [7 Alerts](#7-alerts)
- [8 Service level (SLO)](#8-service-level-slo)
- [9 Daily report](#9-daily-report)
- [10 Common problems](#10-common-problems)
- [11 Routine tasks](#11-routine-tasks)
- [12 Final clean-up](#12-final-clean-up)

## 1 Before you start

### 1.1 About GariGhor

GariGhor manages a parking site. The caretaker checks cars in and out, the system calculates the fee, and the driver can get a receipt by email. The owner gets a daily report.

There are two environments:

- PROD is the live site. It runs on one AWS server in Mumbai (`ap-south-1`).
- DEV is for testing. It runs on a virtual machine on the laptop.

Both run on Kubernetes (k3s). Each part of the system runs in one or more pods. If a pod stops, Kubernetes starts a new one.

The parts are:

- `web`: the web app
- `users-api`: sign-in and staff accounts
- `spaces-api`: parking spaces
- `sessions-api`: check-in and check-out
- `billing-api`: fees and invoices
- `notifier-worker`: receipt emails
- `postgres-0`: databases
- `redis-0`: message queue
- `mailpit-0`: receipt inbox
- Prometheus, Alertmanager and Grafana: monitoring

### 1.2 Install the tools

Install these on the laptop:

- Git Bash
- AWS CLI v2 with the Session Manager plugin
- Terraform 1.11 or newer
- kubectl and Helm 4
- Vagrant and VirtualBox
- Docker Desktop
- Trivy
- Node.js 22 or newer
- Databricks CLI

Then save the sign-in for AWS and Databricks once on the laptop. Both use the profile name `garighor`. A profile is a saved sign-in.

AWS asks for the access key, the secret key and the region. The region is `ap-south-1`:

```bash
aws configure --profile garighor
```

Databricks opens the browser to sign in:

```bash
databricks auth login --profile garighor
```

Check both:

```bash
aws sts get-caller-identity --profile garighor
databricks current-user me --profile garighor
```

Result: your AWS user and your Databricks user.

### 1.3 Show the PROD server

This shows the server ID, the IP address and the state:

```bash
aws ec2 describe-instances \
  --profile garighor \
  --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
  --query "Reservations[].Instances[].[InstanceId, PublicIpAddress, State.Name]" \
  --output table
```

Result: a table with one server in the state `running` or `stopped`. After a rebuild the old server can still be in the list as `terminated`.

The IP address changes after every start. The server ID changes after a rebuild. Some tasks therefore first save the present values in `$ID` and `$IP`.

### 1.4 Connect to the PROD server

There is no SSH. AWS Session Manager is used.

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. Check the pods:

   ```bash
   kubectl get pods --namespace garighor
   ```

Result: a list of all pods with the status `Running`. Finished jobs show `Completed`. To leave the server, type `exit` until you are back on the laptop.

### 1.5 Connect to the DEV cluster

```bash
export KUBECONFIG=~/.kube/garighor-dev.yaml
kubectl get pods --namespace garighor
```

Result: a list of all pods. The DEV VM must be started ([2.3](#23-start-dev)).

### 1.6 Open the site

- PROD: `https://` and the IP address of the server ([1.3](#13-show-the-prod-server))
- DEV: `https://localhost:8443`

The browser shows a warning because the project uses its own certificate. Choose Advanced and continue. The user name and password are in step [11.1](#111-read-a-password).

### 1.7 Options used in the commands

- `\` at the end of a line: the command continues on the next line
- `|`: send the output to the next command
- `>`: save the output in a file
- `--profile garighor`: use the saved sign-in `garighor`
- `ID=$(...)`: save the result of the command in `$ID`
- `tr --delete '\r'`: remove the Windows line ending
- `MSYS_NO_PATHCONV=1` before a command: stop Git Bash from changing names that start with `/`
- `--namespace garighor`: work only with the GariGhor parts in Kubernetes
- `--query`: show only these fields of the AWS answer
- `--output table` or `--output text`: how AWS shows the answer
- `--with-decryption`: show a secret value in readable form
- `--follow`: keep showing new log lines until `Ctrl+C`
- `--wait`: wait until the pods are ready
- `--insecure`: accept the project's own certificate
- `--head`: show only the status of the site, not the page

## 2 Start, stop and restart

PROD starts at 9:00 AM and stops at 7:00 PM, Monday to Friday. This is automatic. It stays off at weekends and on 25 December.

### 2.1 Start PROD

Use this to start the server outside the normal hours.

1. Start the server and wait until it runs:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ec2 start-instances --instance-ids $ID --profile garighor
   aws ec2 wait instance-running --instance-ids $ID --profile garighor
   ```

2. Wait 2 minutes. Then get the new IP address and check the site:

   ```bash
   IP=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].PublicIpAddress" \
     --output text | tr --delete '\r')

   echo $IP
   curl --insecure --head https://$IP/
   ```

Result: the IP address, and `200` in the first line of the answer. All parts start by themselves. No deploy is needed.

At a weekend or on a holiday, stop the server yourself after the work.

### 2.2 Stop PROD

```bash
ID=$(aws ec2 describe-instances \
  --profile garighor \
  --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
            "Name=instance-state-name,Values=running,stopped" \
  --query "Reservations[].Instances[].InstanceId" \
  --output text | tr --delete '\r')

aws ec2 stop-instances --instance-ids $ID --profile garighor
```

On a working day, wait until 6:15 PM. The daily export and a backup run at 6:00 PM. If you stop the server before 7:00 PM, you will get a `site-down` email. This is normal.

### 2.3 Start DEV

```bash
cd ~/projects/garighor/infra/vagrant
vagrant up
```

Result: the DEV site opens at `https://localhost:8443`. The GitHub runner starts by itself.

### 2.4 Stop DEV

```bash
cd ~/projects/garighor/infra/vagrant
vagrant halt
```

### 2.5 Restart one part

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. Restart the part. This example restarts `sessions-api`:

   ```bash
   kubectl rollout restart deployment/sessions-api --namespace garighor
   kubectl rollout status deployment/sessions-api --namespace garighor
   ```

Result: `successfully rolled out`.

For the parts with a name that ends in `-0`, delete the pod. Kubernetes starts it again and the data is kept:

```bash
kubectl delete pod redis-0 --namespace garighor
```

### 2.6 Reboot the PROD server

```bash
ID=$(aws ec2 describe-instances \
  --profile garighor \
  --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
            "Name=instance-state-name,Values=running,stopped" \
  --query "Reservations[].Instances[].InstanceId" \
  --output text | tr --delete '\r')

aws ec2 reboot-instances --instance-ids $ID --profile garighor
```

Result: the site is back after about 1 minute 20 seconds.

## 3 Deploy

A release always goes to DEV first and then to PROD. GitHub Actions does the work.

### 3.1 Deploy to DEV

1. Start the DEV VM:

   ```bash
   cd ~/projects/garighor/infra/vagrant
   vagrant up
   ```

2. Merge the pull request into `main`.
3. In GitHub, open Actions and select the newest CI run.
4. Wait until all jobs are green.

The CI run tests the code, scans it for security problems, builds the images, deploys them to DEV and tests the DEV site.

If you changed a file in `infra/helm/garighor`, also increase the `version` in `Chart.yaml` before the merge.

### 3.2 Deploy to PROD (promote)

The PROD server must be running ([2.1](#21-start-prod)).

1. Check that the CI run on `main` is green, including Deploy to DEV.
2. In GitHub, open Actions, select Promote to PROD and click Run workflow.
3. Tick the approval box. Leave the image tag empty to deploy the version that is now in DEV.
4. Click Run workflow and wait about 3 minutes.
5. Open the site and check it.
6. Add the run to the Release Log page in Redmine.

Result: the log ends with `Smoke check passed` and `Deploy finished`.

You will get some `PartRestarted` emails. This is normal after a deploy.

Do not deploy between 5:50 PM and 6:20 PM, because the export and the backup are running. Do not deploy after 6:30 PM, because the server stops at 7:00 PM.

## 4 Roll back

A rollback changes the application only. The data is not changed.

### 4.1 Automatic rollback

If a deploy to PROD fails, the previous version comes back by itself and the GitHub run turns red. This took 1 minute 10 seconds in the test. Read the log of the run to find the cause.

### 4.2 Roll back with GitHub

Use this when the deploy was successful but the new version has a problem.

1. Open the Release Log page in Redmine and copy the full commit SHA of the last good release.
2. In GitHub, open Actions, select Promote to PROD and click Run workflow.
3. Tick the approval box and paste the SHA into the image tag field.
4. Click Run workflow and wait about 3 minutes.

Result: the log ends with `Smoke check passed`.

Then fix the problem in a new pull request. Until it is merged, do not promote with an empty image tag. It would deploy the faulty version again.

### 4.3 Roll back on the server

Use this only when GitHub is not available.

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. List the releases:

   ```bash
   helm history garighor --namespace garighor
   ```

4. Choose the newest good revision with the status `superseded`. Replace `<revision>` with its number, for example `45`:

   ```bash
   helm rollback garighor <revision> \
     --namespace garighor \
     --wait \
     --timeout 15m
   ```

Result: `Rollback was a success`.

## 5 Rebuild

### 5.1 Rebuild PROD

Use this only when the server is lost, or when a reboot ([2.6](#26-reboot-the-prod-server)) does not help. It takes 10 to 15 minutes. Data saved after the last hourly backup is lost.

1. Check that the last backup has four files:

   ```bash
   aws s3 ls s3://trainee-30243-garighor-s3-backup/postgres/ \
     --recursive \
     --profile garighor \
     | tail --lines 4
   ```

2. Remove the old server. Type `yes` when Terraform asks:

   ```bash
   export AWS_PROFILE=garighor
   cd ~/projects/garighor/infra/terraform/platform
   terraform destroy
   ```

   The last line shows `Destroy complete! Resources: 29 destroyed.`

3. Create the new server. Type `yes` when Terraform asks:

   ```bash
   terraform apply
   ```

   The output shows `Apply complete! Resources: 29 added` and the new IP address.

4. Wait 2 minutes. In GitHub, open Actions, select Restore PROD and click Run workflow. Type `RESTORE-PROD` and leave the other fields empty.
5. Wait about 6 minutes. The log ends with `Restore completed successfully`.
6. Get the new IP address and check the site:

   ```bash
   IP=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].PublicIpAddress" \
     --output text | tr --delete '\r')

   echo $IP
   curl --insecure --head https://$IP/
   ```

7. Open the email "AWS Notification - Subscription Confirmation" and click the confirm link. Without this, no alert emails arrive.
8. Connect to the new server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

9. On the server, count the visits and the invoices:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml

   kubectl exec --namespace garighor postgres-0 -- \
     psql --username postgres --dbname sessions_db --command "SELECT count(*) FROM visits;"

   kubectl exec --namespace garighor postgres-0 -- \
     psql --username postgres --dbname billing_db --command "SELECT count(*) FROM invoices;"
   ```

   If the old server still works, run the same commands there before step 2 and compare the numbers.

Result: the site answers `200` with the data of the last backup.

Restore PROD works only on a new, empty server. Never run it on a server that is in use.

On a new laptop, first copy `terraform.tfvars.example` to `terraform.tfvars` in the `platform` folder and enter the email address for alerts.

The test results are in the [Recovery Plan and Test Report](07-recovery.md).

### 5.2 Rebuild DEV

All data in DEV is lost.

1. Create the virtual machine again:

   ```bash
   cd ~/projects/garighor/infra/vagrant
   vagrant destroy --force
   vagrant up
   ```

2. Copy the cluster login to the laptop:

   ```bash
   timeout 90 vagrant ssh \
     --command "sudo cat /etc/rancher/k3s/k3s.yaml" \
     < /dev/null \
     | tr --delete '\r' \
     > ~/.kube/garighor-dev.yaml
   ```

   This reads the login file in the VM, removes the Windows line endings and saves the file on the laptop.

3. In GitHub, open Settings, Actions, Runners and click New self-hosted runner. Copy the token. It is valid for 1 hour.
4. Install the runner. Replace `<runner-token>` with the copied token:

   ```bash
   MSYS_NO_PATHCONV=1 vagrant upload install-runner.sh /home/vagrant/install-runner.sh
   vagrant ssh --command "bash install-runner.sh <runner-token>"
   ```

5. In GitHub, open the newest CI run on `main` and click Re-run all jobs.

Result: the CI run is green and the DEV site opens.

### 5.3 Build everything in a new AWS account

Use this only to move the project to another AWS account. These steps were not tested from start to end. The rebuild tests covered the `platform` part.

Prepare the AWS account:

1. In IAM, create the GitHub identity provider `token.actions.githubusercontent.com` with the audience `sts.amazonaws.com`. Terraform expects it to exist.
2. Create the permissions boundary policy `BJIT-ACADEMY-YSD6-DEVOPS-CLOUD-TRAINEES-BOUNDARY`. All IAM roles of the project use it. In a BJIT training account it already exists.
3. Create an access key for your user and save it on the laptop as the profile `garighor`.

Change the code in one pull request:

1. Replace the AWS account ID `072262450408` in `.github/workflows`, `scripts` and `infra/helm/garighor`.
2. S3 bucket names are unique in all of AWS. If the old buckets still exist, choose another project name. Then replace `trainee-30243-garighor` and `/trainee-30243/garighor` in the same folders and in the `backend.tf` file of each Terraform folder. Also change `project` in each `variables.tf`.
3. If the GitHub repository is new, change `ci_subject` in `infra/terraform/storage/iam-ci.tf`. Otherwise GitHub cannot sign in to AWS.
4. If the Databricks workspace is new, change `host` under `databricks` in `infra/helm/garighor/values.yaml`.

Build the platform:

1. Create the bucket for the Terraform state. The first run works without the `backend.tf` file, because the bucket does not exist yet:

   ```bash
   export AWS_PROFILE=garighor
   cd ~/projects/garighor/infra/terraform/bootstrap
   mv backend.tf ~/garighor-bootstrap-backend.tf
   terraform init
   terraform apply
   ```

2. Put the file back and move the state into the bucket. Type `yes` when Terraform asks to copy the state:

   ```bash
   mv ~/garighor-bootstrap-backend.tf backend.tf
   terraform init -migrate-state
   ```

3. Create the storage:

   ```bash
   cd ~/projects/garighor/infra/terraform/storage
   terraform init
   terraform apply
   ```

4. Copy the alert settings, enter your email address in `terraform.tfvars` and save the file:

   ```bash
   cd ~/projects/garighor/infra/terraform/platform
   cp terraform.tfvars.example terraform.tfvars
   code terraform.tfvars
   ```

5. Create the server:

   ```bash
   terraform init
   terraform apply
   ```

6. Open the email "AWS Notification - Subscription Confirmation" and click the confirm link.
7. Save a Databricks token ([11.6](#116-renew-the-databricks-token)).
8. Build the DEV VM and its runner ([5.2](#52-rebuild-dev)). Its last step runs CI on `main`, which builds the images.
9. Run Promote to PROD ([3.2](#32-deploy-to-prod-promote)).

Result: the site opens with an empty database.

## 6 Monitoring

### 6.1 Check the health of PROD

1. Open the site ([1.6](#16-open-the-site)).
2. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

3. On the server, list the pods. All pods must be `Running`:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   kubectl get pods --namespace garighor
   ```

4. Check the mailbox for new alert emails.

### 6.2 Open Grafana

1. Read the password. Do not share your screen during this step:

   ```bash
   MSYS_NO_PATHCONV=1 aws ssm get-parameter \
     --profile garighor \
     --name /trainee-30243/garighor/grafana-admin-password \
     --with-decryption \
     --query Parameter.Value \
     --output text
   ```

2. Open the connection to PROD and keep the terminal open:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session \
     --profile garighor \
     --target $ID \
     --document-name AWS-StartPortForwardingSession \
     --parameters "portNumber=30300,localPortNumber=3000"
   ```

3. Go to `http://localhost:3000` and sign in as `admin`.
4. Open the dashboard "GariGhor · Parking Site Overview".

To open Grafana on DEV:

1. Read the password:

   ```bash
   MSYS_NO_PATHCONV=1 aws ssm get-parameter \
     --profile garighor \
     --name /trainee-30243/garighor/dev/grafana-admin-password \
     --with-decryption \
     --query Parameter.Value \
     --output text
   ```

2. Open the connection to DEV and keep the terminal open:

   ```bash
   export KUBECONFIG=~/.kube/garighor-dev.yaml
   kubectl port-forward --namespace garighor service/grafana 3000:3000
   ```

3. Go to `http://localhost:3000` and sign in as `admin`.

### 6.3 Read the logs

PROD, the last 30 minutes of `sessions-api`:

```bash
MSYS_NO_PATHCONV=1 aws logs tail /trainee-30243/garighor/sessions-api --since 30m --profile garighor
```

DEV, the last 50 lines of `sessions-api`:

```bash
export KUBECONFIG=~/.kube/garighor-dev.yaml
kubectl logs --namespace garighor deployment/sessions-api --tail=50
```

Use the name of another part to read its log. The names are in [1.1](#11-about-garighor). PROD logs are kept for 7 days in CloudWatch.

### 6.4 Check the backups

A backup runs every hour while the server is on. A failed backup does not send an alert, so check it once a day.

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. List the jobs:

   ```bash
   kubectl get jobs --namespace garighor
   ```

Result: every job with a name that starts with `backup` shows `Complete`.

If a backup failed, make a new one:

```bash
kubectl create job backup-manual \
  --from=cronjob/backup \
  --namespace garighor
kubectl logs --namespace garighor job/backup-manual --all-containers --follow
```

## 7 Alerts

Alerts arrive by email from AWS Notifications. A second email usually arrives when the problem is solved.

### 7.1 First steps for every alert

1. Check if a deploy, a planned stop or the 9:00 AM start is going on. If yes, wait 10 minutes.
2. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

3. On the server, find the pod with the problem:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   kubectl get pods --namespace garighor
   ```

4. Find the reason. Replace `<pod-name>` with a name from the list, for example `sessions-api-7c55cf448d-khhds`:

   ```bash
   kubectl describe pod <pod-name> --namespace garighor
   kubectl logs <pod-name> --namespace garighor --tail=50
   ```

5. If the alert started after a deploy, roll back ([4.2](#42-roll-back-with-github)).

The `kubectl` commands in the alerts below run on the server, after these steps.

### 7.2 PartDown

Meaning: a part has not worked for 3 minutes. The email shows its name.

Action:

1. If several parts are down, check `postgres-0` first:

   ```bash
   kubectl logs --namespace garighor postgres-0 --tail=50
   ```

2. Restart the part, for example `sessions-api`:

   ```bash
   kubectl rollout restart deployment/sessions-api --namespace garighor
   ```

### 7.3 TargetDown

Meaning: one pod has not answered for 2 minutes.

Action:

1. Find the pod and the reason ([7.1](#71-first-steps-for-every-alert)).
2. Delete the pod. Kubernetes starts a new one:

   ```bash
   kubectl delete pod <pod-name> --namespace garighor
   ```

### 7.4 PartRestarted

Meaning: a pod started in the last 5 minutes. This is normal after a deploy and at 9:00 AM.

Action: at any other time, run `kubectl describe pod` and read the reason under `Last State`. `OOMKilled` means that the pod used too much memory.

### 7.5 GateErrorsHigh

Meaning: more than 5% of check-ins and check-outs have failed for 5 minutes.

Action:

1. Read the log of `sessions-api`:

   ```bash
   kubectl logs --namespace garighor deployment/sessions-api --tail=50
   ```

2. Check that `spaces-api`, `billing-api` and `postgres-0` are running:

   ```bash
   kubectl get pods --namespace garighor
   ```

### 7.6 GateSlow

Meaning: the slowest 5% of check-ins and check-outs have taken more than 1 second for 10 minutes.

Action:

1. Find the part that uses the most CPU:

   ```bash
   kubectl top pods --namespace garighor
   ```

2. Stop other work, for example the simulator.
3. Read the log of the database:

   ```bash
   kubectl logs --namespace garighor postgres-0 --tail=50
   ```

### 7.7 ServiceLevelFastBurn

Meaning: many check-ins and check-outs fail or are slow. The 99.5% goal is in danger.

Action: this is urgent. Follow [7.5](#75-gateerrorshigh) and [7.6](#76-gateslow).

### 7.8 PartErrorsHigh

Meaning: more than 10% of the requests to one part have failed for 10 minutes. The email shows its name.

Action: read the log of that part, for example `billing-api`, and then the log of the database:

```bash
kubectl logs --namespace garighor deployment/billing-api --tail=50
kubectl logs --namespace garighor postgres-0 --tail=50
```

### 7.9 ParkingFull

Meaning: there has been no free parking space for 10 minutes. The system has no fault.

Action: tell the owner. If the site is not full, check out the cars that have already left.

### 7.10 ReceiptEmailsFailing

Meaning: more than 3 receipt emails failed in 15 minutes. The system tries again by itself.

Action: check that `mailpit-0` is running, then read the log of `notifier-worker`:

```bash
kubectl get pod mailpit-0 --namespace garighor
kubectl logs --namespace garighor deployment/notifier-worker --tail=50
```

### 7.11 ReceiptsGivenUp

Meaning: a receipt email failed 5 times and is not sent again. The invoice is safe.

Action: solve the mail problem ([7.10](#710-receiptemailsfailing)). The owner can open the invoice in the web app.

### 7.12 InvoicesNotQueued

Meaning: receipts have been waiting for Redis for 15 minutes.

Action: check that `redis-0` is running:

```bash
kubectl get pod redis-0 --namespace garighor
```

When Redis is back, the receipts are sent by themselves.

### 7.13 site-down

Meaning: the site did not answer two times in a row.

Action:

1. Check that the server is running ([1.3](#13-show-the-prod-server)). If it is stopped, start it ([2.1](#21-start-prod)).
2. Check the pods ([6.1](#61-check-the-health-of-prod)).
3. If you cannot connect to the server, reboot it ([2.6](#26-reboot-the-prod-server)).
4. If the reboot does not help, rebuild PROD ([5.1](#51-rebuild-prod)).

### 7.14 server-status

Meaning: AWS has reported a problem with the server or its hardware for 10 minutes.

Action: stop the server ([2.2](#22-stop-prod)), wait until it is stopped, and start it again ([2.1](#21-start-prod)). If this does not help, rebuild PROD ([5.1](#51-rebuild-prod)).

### 7.15 cpu-credits-charged

Meaning: the server used a lot of CPU and AWS charged a small extra amount. The system has no fault.

Action: check the cost ([11.8](#118-check-the-cost)).

### 7.16 uptime-check-failing

Meaning: the check that tests the site from outside has failed. A real problem could be missed.

Action: open the site yourself ([1.6](#16-open-the-site)), then read the log of the check:

```bash
MSYS_NO_PATHCONV=1 aws logs tail /trainee-30243/garighor/uptime-check --since 1h --profile garighor
```

### 7.17 Daily report failed

Meaning: Databricks sent an email that `garighor-daily-report` failed.

Action: follow step [9.6](#96-fix-a-failed-report).

## 8 Service level (SLO)

### 8.1 The goal

99.5% of check-ins and check-outs are successful and take less than 1 second, during working hours. This means that 5 of 1,000 may fail or be slow. This is the error budget.

### 8.2 How it is measured

Prometheus counts every check-in and check-out in `sessions-api`. A request is good when it has no server error and takes less than 1 second. The service level is the share of good requests.

### 8.3 Read the service level

Open Grafana ([6.2](#62-open-grafana)) and go to section 4 of the dashboard. It shows the service level and the error budget that is left.

If the boxes are empty, nobody used the gate in that time. Run the simulator ([11.3](#113-run-the-simulator)).

### 8.4 Measured result

100% on PROD on 21 December 2026, from 12:05 PM to 12:40 PM, with 927 requests (#663917).

## 9 Daily report

### 9.1 How it works

This runs every working day:

- 6:00 PM: the export job on PROD saves the new and changed visits and invoices to S3 and Databricks.
- 6:30 PM: the Databricks job `garighor-daily-report` starts.
- Bronze loads the files, silver cleans the data, and gold calculates the numbers.
- The dashboard GariGhor Daily Parking Report shows the result.

Each step checks the data. If a check fails, the job stops and sends an email. The original files are never changed.

### 9.2 Check the report

1. In Databricks, open Jobs & Pipelines, select `garighor-daily-report` and open Runs. The run must be successful.
2. Open Dashboards and select GariGhor Daily Parking Report.
3. To see the data checks of one day, run this in the SQL Editor:

   ```sql
   SELECT run_date, layer, rule, severity, failed_rows, passed, checked_at
   FROM workspace.garighor.dq_check_results
   WHERE run_date = DATE'2026-12-21'
   ORDER BY checked_at DESC, layer, rule
   ```

### 9.3 Re-run one day

This example runs 21 December again:

```bash
cd ~/projects/garighor/data/databricks
databricks bundle run daily_report --params run_date=2026-12-21
```

Result: `TERMINATED SUCCESS`. The numbers stay the same. Nothing is counted twice.

### 9.4 Backfill missed days

Run the missed days one after the other. Start with the oldest day:

```bash
cd ~/projects/garighor/data/databricks
databricks bundle run daily_report --params run_date=2026-12-17
databricks bundle run daily_report --params run_date=2026-12-18
```

Wait for `TERMINATED SUCCESS` before you run the next day. Do not run weekends and holidays, because they have no files.

### 9.5 Run the export again

Do this on the same day, before the server stops.

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. Run the export:

   ```bash
   kubectl delete job export-manual \
     --namespace garighor \
     --ignore-not-found
   kubectl create job export-manual \
     --from=cronjob/export \
     --namespace garighor
   kubectl logs --namespace garighor job/export-manual --all-containers --follow
   ```

4. On the laptop, run the report for that day ([9.3](#93-re-run-one-day)).

### 9.6 Fix a failed report

Open the failed run in Databricks and find the name of the failed check.

`bronze_files_present`: the file of that day is missing.

1. Check if the file is in S3. Use the date you need:

   ```bash
   aws s3 ls s3://trainee-30243-garighor-s3-data-raw/visits/date=2026-12-21/ --profile garighor
   aws s3 ls s3://trainee-30243-garighor-s3-data-raw/invoices/date=2026-12-21/ --profile garighor
   ```

2. If the files are not in S3, run the export again ([9.5](#95-run-the-export-again)).
3. If the files are in S3, the Databricks token has probably expired. Renew it ([11.6](#116-renew-the-databricks-token)) and copy the files to Databricks. This example copies the visits. Do the same for the invoices:

   ```bash
   aws s3 cp \
     s3://trainee-30243-garighor-s3-data-raw/visits/date=2026-12-21/visits-1800.csv \
     visits-1800.csv \
     --profile garighor

   databricks fs cp \
     visits-1800.csv \
     dbfs:/Volumes/workspace/garighor/raw/visits/date=2026-12-21/visits-1800.csv \
     --profile garighor

   rm visits-1800.csv
   ```

4. Run the day again ([9.3](#93-re-run-one-day)).

`bronze_rows_loaded`: the file was not read completely. Check that the file is complete, then run the day again ([9.3](#93-re-run-one-day)).

A failed check in silver: a value is missing or wrong. Read the check in `dq_check_results` ([9.2](#92-check-the-report)) and correct the cause in the application. The next export brings the corrected data.

A failed check in gold: the totals do not match. Correct the notebook in a pull request, run `databricks bundle deploy` in `data/databricks`, then run the day again ([9.3](#93-re-run-one-day)).

A warning: the report is complete. It only tells you about a day without visits, or a car that was parked for more than 24 hours.

### 9.7 Build all report tables again

Use this when the tables are lost or wrong. Do not do it between 6:00 PM and 6:45 PM.

1. In the SQL Editor, save the present numbers:

   ```sql
   SELECT report_date, entries, exits, invoices, revenue_bdt, peak_cars_parked
   FROM workspace.garighor.gold_daily_summary
   ORDER BY report_date
   ```

2. Delete the tables:

   ```sql
   DROP TABLE IF EXISTS workspace.garighor.bronze_visits;
   DROP TABLE IF EXISTS workspace.garighor.bronze_invoices;
   DROP TABLE IF EXISTS workspace.garighor.silver_visits;
   DROP TABLE IF EXISTS workspace.garighor.silver_invoices;
   DROP TABLE IF EXISTS workspace.garighor.gold_daily_summary;
   DROP TABLE IF EXISTS workspace.garighor.gold_hourly;
   ```

3. List the days that have files. The folder `date=2026-12-04` is old test data; do not run it:

   ```bash
   databricks fs ls dbfs:/Volumes/workspace/garighor/raw/visits/ --profile garighor
   ```

4. Run all other days, oldest first ([9.4](#94-backfill-missed-days)).
5. Run the query from step 1 again. The numbers must be the same.

## 10 Common problems

### 10.1 No answer from the site (Failed to connect)

The server is stopped or still starting. Check the server ([1.3](#13-show-the-prod-server)). After a start, wait 2 minutes.

### 10.2 Error 401

An API was opened without signing in. This is normal.

### 10.3 Error 404 on every page

The application is not installed on the server yet. After a rebuild, run Restore PROD ([5.1](#51-rebuild-prod)).

### 10.4 Error 503

A part of the application is not running. Find the pod with the problem ([7.1](#71-first-steps-for-every-alert)).

### 10.5 ImagePullBackOff

The server cannot download an image. The image tag is probably wrong. Read the reason with `kubectl describe pod` ([7.1](#71-first-steps-for-every-alert)).

### 10.6 Expected exactly one running PROD server

Promote to PROD shows this error when the server is stopped. Start the server ([2.1](#21-start-prod)) and run the workflow again.

### 10.7 Another operation is in progress

The full message is `another operation (install/upgrade/rollback) is in progress`. A deploy was interrupted and Helm is locked.

1. For PROD, connect to the server ([1.4](#14-connect-to-the-prod-server)). For DEV, run on the laptop:

   ```bash
   export KUBECONFIG=~/.kube/garighor-dev.yaml
   ```

2. List the releases. The last line shows `pending-upgrade`:

   ```bash
   helm history garighor --namespace garighor
   ```

3. Roll back to the last good revision. Replace `<revision>` with its number, for example `45`:

   ```bash
   helm rollback garighor <revision> \
     --namespace garighor \
     --wait \
     --timeout 15m
   ```

4. Deploy again.

### 10.8 Deploy to DEV does not start

The DEV VM is off. Start it, and the job continues by itself:

```bash
cd ~/projects/garighor/infra/vagrant
vagrant up
```

### 10.9 Deploy to DEV fails or does not finish

The DEV VM is too slow. The run shows `TLS handshake timeout`, or a pod stays at `0/1` or `Terminating`.

1. If the run is still going, cancel it in GitHub Actions.
2. Restart the VM:

   ```bash
   cd ~/projects/garighor/infra/vagrant
   vagrant reload
   ```

3. Wait until all pods are ready:

   ```bash
   export KUBECONFIG=~/.kube/garighor-dev.yaml
   kubectl get pods --namespace garighor
   ```

4. If Helm is locked, follow step [10.7](#107-another-operation-is-in-progress).
5. In GitHub, open the run and click Re-run failed jobs.

### 10.10 kubectl shows "certificate signed by unknown authority"

Cause: `kubectl` cannot find the DEV login file. The error shows `localhost:8443` or `localhost:8080`, which is the website, not the cluster.

Action: run this in the same terminal, then try again:

```bash
unset MSYS_NO_PATHCONV
export KUBECONFIG=~/.kube/garighor-dev.yaml
kubectl get pods --namespace garighor
```

### 10.11 Grafana shows "No data"

Cause: there was no traffic, or the server was rebuilt. A rebuild deletes the old measurements.

Action: run the simulator ([11.3](#113-run-the-simulator)), wait 2 minutes and refresh the dashboard.

### 10.12 TargetNotConnected

Cause: the server is stopped, or it is still starting.

Action: check the server ([1.3](#13-show-the-prod-server)). If it is `stopped`, start it ([2.1](#21-start-prod)). If it is `running`, wait 2 minutes and connect again.

### 10.13 The port is already in use

Cause: another terminal still has a connection open on the same port, for example Grafana of PROD and Grafana of DEV on port 3000.

Action: press `Ctrl+C` in the other terminal, or close it. Then run the command again.

### 10.14 CI stops at the security scan

Cause: Trivy found a serious vulnerability that has a fix.

Action:

1. In GitHub, open the failed job and read the name of the package and the fixed version.
2. Update that package or the base image in a new pull request.

Do not change `infra/grafana` or `.github/workflows/ci.yml` before a Grafana version without findings is released. A change there builds the Grafana image again, and the scan stops the release. The reason is in ADR 0011 and ADR 0016.

### 10.15 Data was deleted or changed by mistake

Data can only be restored on a new server, so everything saved after the chosen backup is lost.

1. Show the backups. The folder names use UTC, which is 6 hours behind Dhaka time:

   ```bash
   aws s3 ls s3://trainee-30243-garighor-s3-backup/postgres/ \
     --recursive \
     --profile garighor
   ```

2. Choose the last folder from before the mistake, for example `postgres/2026-12-21/0900`.
3. Rebuild PROD ([5.1](#51-rebuild-prod)). In step 4, paste the folder name into the backup folder field.

## 11 Routine tasks

### 11.1 Read a password

This example shows the password of the owner in PROD:

```bash
MSYS_NO_PATHCONV=1 aws ssm get-parameter \
  --profile garighor \
  --name /trainee-30243/garighor/owner-password \
  --with-decryption \
  --query Parameter.Value \
  --output text
```

Other names are `owner-username` and `grafana-admin-password`. For DEV, use `/trainee-30243/garighor/dev/` in front of the name.

Do not run this command while you share your screen.

### 11.2 Open the receipt inbox (Mailpit)

PROD needs two terminals on the laptop. Keep both open.

1. In the first terminal, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the connection to Mailpit:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   kubectl port-forward --namespace garighor service/mailpit 8025:8025
   ```

3. In the second terminal, connect the laptop:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session \
     --profile garighor \
     --target $ID \
     --document-name AWS-StartPortForwardingSession \
     --parameters "portNumber=8025,localPortNumber=8025"
   ```

4. Go to `http://localhost:8025`.

DEV needs only one terminal:

```bash
export KUBECONFIG=~/.kube/garighor-dev.yaml
kubectl port-forward --namespace garighor service/mailpit 8025:8025
```

### 11.3 Run the simulator

The simulator checks 20 cars in and out on PROD. Use it to test the gate and to fill the dashboard. These cars are also counted in the daily report.

1. Read the user name and the password of the owner. They are not shown:

   ```bash
   export OWNER_USERNAME=$(MSYS_NO_PATHCONV=1 aws ssm get-parameter \
     --profile garighor \
     --name /trainee-30243/garighor/owner-username \
     --query Parameter.Value \
     --output text | tr --delete '\r')

   export OWNER_PASSWORD=$(MSYS_NO_PATHCONV=1 aws ssm get-parameter \
     --profile garighor \
     --name /trainee-30243/garighor/owner-password \
     --with-decryption \
     --query Parameter.Value \
     --output text | tr --delete '\r')
   ```

   `tr --delete '\r'` removes the Windows line ending.

2. Get the IP address of the server and set the address of each API:

   ```bash
   IP=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].PublicIpAddress" \
     --output text | tr --delete '\r')

   export USERS_URL=https://$IP
   export SPACES_URL=https://$IP
   export SESSIONS_URL=https://$IP
   export BILLING_URL=https://$IP
   ```

3. Accept the project's own certificate in this terminal:

   ```bash
   export NODE_TLS_REJECT_UNAUTHORIZED=0
   ```

4. Start the simulator:

   ```bash
   cd ~/projects/garighor
   node scripts/simulate.mjs 20
   ```

5. Close the terminal, because it still holds the password.

### 11.4 Scan the images

Do this before a release. Docker Desktop must be running.

1. Update `main`:

   ```bash
   cd ~/projects/garighor
   git switch main
   git pull
   ```

2. Sign in to the image registry:

   ```bash
   aws ecr get-login-password --profile garighor \
     | docker login \
       --username AWS \
       --password-stdin \
       072262450408.dkr.ecr.ap-south-1.amazonaws.com
   ```

3. Save the names of all PROD images in a file:

   ```bash
   helm template garighor infra/helm/garighor \
     --values infra/helm/garighor/values-prod.yaml \
     --set image.tag=$(git rev-parse HEAD) \
     | grep "image: " \
     | sed 's/.*image: //' \
     | tr --delete '"\r' \
     | sort --unique \
     > /tmp/images.txt
   ```

   `helm template` prints the release files. The other parts keep only the image names, each one once.

4. Scan every image in the file:

   ```bash
   for IMAGE in $(cat /tmp/images.txt); do
     echo "$IMAGE"
     trivy image "$IMAGE" \
       --quiet \
       --scanners vuln \
       --severity HIGH,CRITICAL \
       --ignore-unfixed \
       --table-mode summary
   done
   ```

5. Sign out of the registry:

   ```bash
   docker logout 072262450408.dkr.ecr.ap-south-1.amazonaws.com
   ```

Result: one table for each image. The number of vulnerabilities must be `0` for all images except Prometheus, Alertmanager and Grafana. Their findings are explained in ADR 0011.

If another image has findings, update its version and deploy again.

### 11.5 Renew the HTTPS certificate

The certificate is valid for 365 days.

1. On the laptop, connect to the server:

   ```bash
   ID=$(aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Name,Values=trainee-30243-garighor-ec2-app-01" \
               "Name=instance-state-name,Values=running,stopped" \
     --query "Reservations[].Instances[].InstanceId" \
     --output text | tr --delete '\r')

   aws ssm start-session --profile garighor --target $ID
   ```

2. On the server, open the admin shell:

   ```bash
   sudo --login
   export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
   ```

3. Delete the old certificate:

   ```bash
   kubectl delete secret garighor-tls --namespace garighor
   ```

4. In GitHub, run Promote to PROD ([3.2](#32-deploy-to-prod-promote)). It creates a new certificate.

### 11.6 Renew the Databricks token

The export needs this token. It is valid for 14 days. The present token ends on 31 December 2026.

1. Create a token. It is shown only once, so do not share your screen:

   ```bash
   databricks tokens create \
     --comment garighor-daily-export \
     --lifetime-seconds 1209600 \
     --profile garighor
   ```

   If the command asks you to sign in, run `databricks auth login --profile garighor` first.

2. Copy the value of `token_value`. Run the next command, paste the value and press Enter:

   ```bash
   read TOKEN
   ```

3. Save the token in AWS:

   ```bash
   MSYS_NO_PATHCONV=1 aws ssm put-parameter \
     --profile garighor \
     --name /trainee-30243/garighor/databricks-token \
     --type SecureString \
     --overwrite \
     --value "$TOKEN"
   ```

4. Remove the token from the terminal:

   ```bash
   unset TOKEN
   ```

Result: a new version number. No deploy is needed.

### 11.7 Change the passwords

Plan this with a stop of the system. A higher `secrets_version` in `infra/terraform/storage` creates new passwords, but the databases and the owner account keep the old ones. They must be changed too, or the next deploy fails. This was not tested on PROD. See ADR 0005.

### 11.8 Check the cost

Do this twice a week. Change `End` to the date of tomorrow:

```bash
aws ce get-cost-and-usage \
  --profile garighor \
  --region us-east-1 \
  --time-period Start=2026-12-01,End=2026-12-24 \
  --granularity MONTHLY \
  --metrics UnblendedCost \
  --group-by Type=DIMENSION,Key=SERVICE \
  --filter '{"Tags": {"Key": "Owner", "Values": ["trainee-30243"]}}' \
  --query "ResultsByTime[0].Groups[].[Keys[0], Metrics.UnblendedCost.Amount]" \
  --output table
```

Result: the cost of each AWS service in USD. The numbers are about one day old. See the [Cost Report](08-cost-report.md).

### 11.9 Replace the AWS access key

Do this at once if the key was shared or lost.

1. In the AWS console, open IAM, your user and Security credentials.
2. Deactivate the old key and create a new one.
3. Save the new key on the laptop. The region is `ap-south-1`:

   ```bash
   aws configure --profile garighor
   ```

4. Check that it works:

   ```bash
   aws sts get-caller-identity --profile garighor
   ```

5. Delete the old key in the AWS console.

GitHub Actions and the server do not use this key, so they keep working.

## 12 Final clean-up

This deletes the project, including backups, data and images. It cannot be undone. Follow the order.

### 12.1 Stop the daily report

In Databricks, open the job `garighor-daily-report` and pause its schedule.

### 12.2 Delete the platform

This deletes the server, the network and the alarms:

```bash
export AWS_PROFILE=garighor
cd ~/projects/garighor/infra/terraform/platform
terraform destroy
```

### 12.3 Delete the storage

This deletes the backups, the data, the images and the passwords:

```bash
export AWS_PROFILE=garighor
cd ~/projects/garighor/infra/terraform/storage
terraform destroy
```

If Terraform shows `AccessDeniedException` for the schedule group, ask the owner of the AWS account for the permission `scheduler:DeleteSchedule`. Only the empty group remains, and it has no cost.

### 12.4 Delete the Terraform state

Do this only when [12.3](#123-delete-the-storage) is complete. Type `yes` when Terraform asks to copy the state:

```bash
export AWS_PROFILE=garighor
cd ~/projects/garighor/infra/terraform/bootstrap
mv backend.tf ~/garighor-bootstrap-backend.tf
terraform init -migrate-state
terraform destroy
```

### 12.5 Check that everything is deleted

1. Servers. They may still be shown as `terminated` for about an hour:

   ```bash
   aws ec2 describe-instances \
     --profile garighor \
     --filters "Name=tag:Owner,Values=trainee-30243" \
     --query "Reservations[].Instances[].[InstanceId, State.Name]" \
     --output table
   ```

2. Disks:

   ```bash
   aws ec2 describe-volumes \
     --profile garighor \
     --filters "Name=tag:Owner,Values=trainee-30243" \
     --query "Volumes[].VolumeId" \
     --output text
   ```

3. Images:

   ```bash
   aws ecr describe-repositories --output text --profile garighor | grep trainee-30243
   ```

4. Storage buckets:

   ```bash
   aws s3 ls --profile garighor | grep trainee-30243
   ```

Result: no running server, and no output for steps 2 to 4. Save the output in Redmine as proof.

### 12.6 Delete the access

1. Delete the AWS access key.
2. Delete the Databricks token.
3. In GitHub, open Settings, Actions, Runners and remove the runner.
