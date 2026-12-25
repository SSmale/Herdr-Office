#!/bin/sh
# FA-078: an AWS EC2 instance as a remote node. NOTHING here runs unless you type the subcommand; it spends money only on `create`.
#   sh factory/remote-prove/ec2-node.sh plan                 prints what create would do and what it costs; calls nothing
#   sh factory/remote-prove/ec2-node.sh create --yes         key pair, security group (ssh from your IP only), one instance; prints the ssh line
#   sh factory/remote-prove/ec2-node.sh setup <user@host>    installs git, python3, node, claude on it over ssh (idempotent)
#   sh factory/remote-prove/ec2-node.sh destroy --yes        terminates the instance and deletes the key pair and group; run it when done
# Needs the aws CLI logged in (`aws sts get-caller-identity`). Settings by environment: EC2_REGION (us-east-1), EC2_TYPE (t3.small),
# EC2_NAME (herdr-node-demo), EC2_KEY (~/.ssh/herdr-ec2). Everything created is tagged Name=$EC2_NAME so destroy finds exactly it.
set -eu
region=${EC2_REGION:-us-east-1}; type=${EC2_TYPE:-t3.small}; name=${EC2_NAME:-herdr-node-demo}; key=${EC2_KEY:-$HOME/.ssh/herdr-ec2}
cmd=${1:-plan}; shift || true
yes=no; [ "${1:-}" = "--yes" ] && yes=yes

need_yes() { [ "$yes" = yes ] || { echo "refusing: $cmd changes your AWS account; add --yes"; exit 2; }; }
aws_() { aws --region "$region" "$@"; }

case "$cmd" in
plan)
  cat <<TXT
Would create in $region (nothing is created by this command):
  - 1 key pair "$name" from ${key}.pub (made with ssh-keygen if missing)
  - 1 security group "$name": inbound tcp 22 from your current public IP only
  - 1 instance, type $type, Ubuntu 24.04 LTS (latest AMI from AWS's public SSM parameter), 16 GB gp3 disk, tag Name=$name
Cost (approximate; check https://aws.amazon.com/ec2/pricing/on-demand/ for today's numbers):
  $type at about 0.02 USD per hour on demand in us-east-1 (t3.micro about 0.01), a 16 GB gp3 disk about 0.002 USD per hour,
  a public IPv4 address about 0.005 USD per hour. A four hour demo is about 0.10 USD; left running a month, about 20 USD.
  Run destroy when done; check with: aws --region $region ec2 describe-instances --filters Name=tag:Name,Values=$name
TXT
  ;;
create)
  need_yes
  [ -f "$key" ] || ssh-keygen -t ed25519 -N '' -f "$key" -C "$name"
  aws_ ec2 import-key-pair --key-name "$name" --public-key-material "fileb://${key}.pub" >/dev/null
  vpc=$(aws_ ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
  sg=$(aws_ ec2 create-security-group --group-name "$name" --description "herdr node demo" --vpc-id "$vpc" --query GroupId --output text)
  myip=$(curl -fsS https://checkip.amazonaws.com | tr -d '\n')
  aws_ ec2 authorize-security-group-ingress --group-id "$sg" --protocol tcp --port 22 --cidr "$myip/32" >/dev/null
  ami=$(aws_ ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id --query Parameter.Value --output text)
  id=$(aws_ ec2 run-instances --image-id "$ami" --instance-type "$type" --key-name "$name" --security-group-ids "$sg" \
    --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=16,VolumeType=gp3}' \
    --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$name}]" --query 'Instances[0].InstanceId' --output text)
  aws_ ec2 wait instance-running --instance-ids "$id"
  ip=$(aws_ ec2 describe-instances --instance-ids "$id" --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
  echo "instance $id at $ip"
  echo "next: sh factory/remote-prove/ec2-node.sh setup ubuntu@$ip"
  echo "then: hc machine add --name ec2 --install --via \"ssh -i $key ubuntu@$ip\" ; sh factory/remote-prove/prove-machine.sh ec2 <floor>" ;;
setup)
  host=${1:?usage: setup <user@host>}
  ssh -i "$key" -o StrictHostKeyChecking=accept-new "$host" 'sudo apt-get update -qq && sudo apt-get install -y -qq git python3 curl ca-certificates \
    && { command -v node >/dev/null || { curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash - && sudo apt-get install -y -qq nodejs; }; } \
    && { command -v claude >/dev/null || sudo npm install -g @anthropic-ai/claude-code; } && mkdir -p ~/work && git --version && python3 --version && node --version'
  echo "manual: ssh in, run claude once and /login (or use a gateway), git clone the floor's repository into ~/work" ;;
destroy)
  need_yes
  ids=$(aws_ ec2 describe-instances --filters "Name=tag:Name,Values=$name" Name=instance-state-name,Values=pending,running,stopped,stopping --query 'Reservations[].Instances[].InstanceId' --output text)
  [ -z "$ids" ] || { aws_ ec2 terminate-instances --instance-ids $ids >/dev/null; aws_ ec2 wait instance-terminated --instance-ids $ids; }
  aws_ ec2 delete-security-group --group-name "$name" 2>/dev/null || echo "note: security group not deleted (gone already, or still in use)"
  aws_ ec2 delete-key-pair --key-name "$name" >/dev/null 2>&1 || true
  echo "destroyed instances: ${ids:-none}" ;;
*) echo "usage: ec2-node.sh plan | create --yes | setup <user@host> | destroy --yes"; exit 2 ;;
esac
