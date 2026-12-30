#!/usr/bin/env python3
"""Generate per-node configuration. Reads simple KEY=value settings, not shell code."""
import argparse
import pathlib
import re
import xml.etree.ElementTree as ET

p = argparse.ArgumentParser()
p.add_argument('config')
p.add_argument('output')
a = p.parse_args()
settings = {}
for line in pathlib.Path(a.config).read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    key, value = line.split('=', 1)
    if not re.fullmatch(r'[A-Z_0-9]+', key) or not re.fullmatch(r'[A-Za-z0-9_./:@-]+', value):
        raise ValueError('Invalid config line: ' + line)
    settings[key] = value
required = ['NODE1','NODE2','NODE3','CLUSTER_USER','JAVA_HOME','HADOOP_HOME','SPARK_HOME','ZK_HOME','DATA_ROOT']
if any(k not in settings for k in required):
    raise ValueError('Missing settings: ' + ', '.join(k for k in required if k not in settings))
n = [settings[f'NODE{i}'] for i in range(1, 4)]
if len(set(n)) != 3:
    raise ValueError('Node addresses must be distinct')
s = settings
root = pathlib.Path(a.output)

def xml(path, props):
    config = ET.Element('configuration')
    for key, value in props.items():
        entry = ET.SubElement(config, 'property')
        ET.SubElement(entry, 'name').text = key
        ET.SubElement(entry, 'value').text = str(value)
    ET.indent(config)
    ET.ElementTree(config).write(path, encoding='unicode', xml_declaration=True)

for index in range(1, 4):
    out = root / f'node{index}'
    out.mkdir(parents=True, exist_ok=True)
    zk = ','.join(f'{host}:2181' for host in n)
    xml(out/'core-site.xml', {'fs.defaultFS':'hdfs://demoha','ha.zookeeper.quorum':zk, 'hadoop.tmp.dir':s['DATA_ROOT']+'/tmp'})
    xml(out/'hdfs-site.xml', {
        'dfs.nameservices':'demoha', 'dfs.ha.namenodes.demoha':'nn1,nn2',
        'dfs.namenode.rpc-address.demoha.nn1':n[0]+':8020', 'dfs.namenode.rpc-address.demoha.nn2':n[1]+':8020',
        'dfs.namenode.http-address.demoha.nn1':n[0]+':9870', 'dfs.namenode.http-address.demoha.nn2':n[1]+':9870',
        'dfs.namenode.shared.edits.dir':'qjournal://'+ ';'.join(host+':8485' for host in n)+'/demoha',
        'dfs.journalnode.edits.dir':s['DATA_ROOT']+'/journal',
        'dfs.namenode.name.dir':'file://'+s['DATA_ROOT']+'/name',
        'dfs.datanode.data.dir':'file://'+s['DATA_ROOT']+'/data',
        'dfs.replication':'3', 'dfs.namenode.heartbeat.recheck-interval':'60000',
        'dfs.client.failover.proxy.provider.demoha':'org.apache.hadoop.hdfs.server.namenode.ha.ConfiguredFailoverProxyProvider',
        'dfs.ha.automatic-failover.enabled':'true',
        'dfs.ha.fencing.methods':'sshfence',
        'dfs.ha.fencing.ssh.private-key-files':f'/home/{s["CLUSTER_USER"]}/.ssh/id_ed25519',
        'dfs.ha.fencing.ssh.connect-timeout':'5000',
    })
    yarn = {'yarn.resourcemanager.ha.enabled':'true','yarn.resourcemanager.cluster-id':'demo-yarn',
        'yarn.resourcemanager.ha.rm-ids':'rm1,rm2','yarn.resourcemanager.hostname.rm1':n[0], 'yarn.resourcemanager.hostname.rm2':n[1],
        'yarn.resourcemanager.webapp.address.rm1':n[0]+':8088', 'yarn.resourcemanager.webapp.address.rm2':n[1]+':8088',
        'yarn.resourcemanager.zk-address':zk,'yarn.resourcemanager.recovery.enabled':'true',
        'yarn.resourcemanager.store.class':'org.apache.hadoop.yarn.server.resourcemanager.recovery.ZKRMStateStore',
        'yarn.nodemanager.aux-services':'mapreduce_shuffle',
        'yarn.nodemanager.resource.memory-mb':'4096','yarn.scheduler.maximum-allocation-mb':'4096',
        'yarn.nodemanager.resource.cpu-vcores':'2','yarn.scheduler.maximum-allocation-vcores':'2',
        'yarn.nodemanager.env-whitelist':'JAVA_HOME,HADOOP_COMMON_HOME,HADOOP_HDFS_HOME,HADOOP_CONF_DIR,CLASSPATH_PREPEND_DISTCACHE,HADOOP_YARN_HOME,HADOOP_MAPRED_HOME',
        'yarn.log-aggregation-enable':'true'}
    if index <= 2:
        yarn['yarn.resourcemanager.ha.id'] = f'rm{index}'
    xml(out/'yarn-site.xml', yarn)
    xml(out/'mapred-site.xml', {'mapreduce.framework.name':'yarn','mapreduce.application.classpath':'$HADOOP_MAPRED_HOME/share/hadoop/mapreduce/*,$HADOOP_MAPRED_HOME/share/hadoop/mapreduce/lib/*'})
    (out/'hadoop-env.sh').write_text(f'export JAVA_HOME={s["JAVA_HOME"]}\nexport HADOOP_MAPRED_HOME={s["HADOOP_HOME"]}\n')
    (out/'spark-env.sh').write_text(f'export JAVA_HOME={s["JAVA_HOME"]}\nexport HADOOP_CONF_DIR={s["HADOOP_HOME"]}/etc/hadoop\n')
    (out/'zoo.cfg').write_text('tickTime=2000\ninitLimit=10\nsyncLimit=5\ndataDir='+s['DATA_ROOT']+'/zookeeper\nclientPort=2181\n'+''.join(f'server.{i}={host}:2888:3888\n' for i,host in enumerate(n,1)))
    (out/'myid').write_text(str(index)+'\n')
print('Generated configuration in', root)
