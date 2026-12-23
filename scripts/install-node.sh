#!/usr/bin/env bash
# Run on each fresh Ubuntu 22.04 VM. Installs into /opt; requires sudo.
set -euo pipefail
if [[ $EUID -eq 0 ]]; then echo 'Run as the cluster user, not root' >&2; exit 1; fi
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y openjdk-17-jdk-headless python3 curl openssh-client openssh-server psmisc
mkdir -p "$HOME/downloads"
install_archive() {
  local url=$1 name=$2 link=$3
  if [[ -e /opt/$link ]]; then echo "/opt/$link exists; leaving it unchanged"; return; fi
  curl -fL --retry 3 "$url" -o "$HOME/downloads/$name.tgz"
  sudo tar -xzf "$HOME/downloads/$name.tgz" -C /opt
  sudo ln -s "/opt/$name" "/opt/$link"
}
install_archive https://archive.apache.org/dist/hadoop/common/hadoop-3.5.0/hadoop-3.5.0.tar.gz hadoop-3.5.0 hadoop
install_archive https://archive.apache.org/dist/spark/spark-4.0.0/spark-4.0.0-bin-hadoop3.tgz spark-4.0.0-bin-hadoop3 spark
install_archive https://archive.apache.org/dist/zookeeper/zookeeper-3.9.3/apache-zookeeper-3.9.3-bin.tar.gz apache-zookeeper-3.9.3-bin zookeeper
sudo mkdir -p /var/lib/hadoop-demo/{name,data,journal,zookeeper,tmp} /opt/hadoop/logs /opt/spark/logs /opt/zookeeper/logs
sudo chown -R "$(id -un):$(id -gn)" /var/lib/hadoop-demo /opt/hadoop-3.5.0 /opt/spark-4.0.0-bin-hadoop3 /opt/apache-zookeeper-3.9.3-bin
