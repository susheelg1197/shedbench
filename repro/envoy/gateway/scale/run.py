import http.client,json,subprocess,time,urllib.request,sys,os
IMG=sys.argv[1]; HZ=os.sysconf('SC_CLK_TCK')
A="type.googleapis.com/envoy.extensions.filters."
def cfg(n):
    ac=lambda i:{"name":f"envoy.filters.http.adaptive_concurrency/p/l/r{i}","disabled":True,"typed_config":{"@type":A+"http.adaptive_concurrency.v3.AdaptiveConcurrency","gradient_controller_config":{"concurrency_limit_params":{"concurrency_update_interval":"0.1s","max_concurrency_limit":1000},"min_rtt_calc_params":{"interval":"60s","request_count":50}}}}
    router={"name":"envoy.filters.http.router","typed_config":{"@type":A+"http.router.v3.Router"}}
    def hcm(name,port,routes,fs): return {"name":name,"address":{"socket_address":{"address":"0.0.0.0","port_value":port}},"filter_chains":[{"filters":[{"name":"hcm","typed_config":{"@type":A+"network.http_connection_manager.v3.HttpConnectionManager","stat_prefix":name,"route_config":{"virtual_hosts":[{"name":"v","domains":["*"],"routes":routes}]},"http_filters":fs+[router]}}]}]}
    # One route per filter, /r0/ to /rN/, each enabling its own. The load goes to the first.
    def route(i): return {"match":{"prefix":f"/r{i}/"},"route":{"cluster":"b"},"typed_per_filter_config":{ac(i)["name"]:{"@type":"type.googleapis.com/envoy.config.route.v3.FilterConfig","config":{}}}}
    rs=[route(i) for i in range(n)] or [{"match":{"prefix":"/"},"route":{"cluster":"b"}}]
    return {"admin":{"address":{"socket_address":{"address":"0.0.0.0","port_value":19000}}},"static_resources":{"listeners":[hcm("front",10000,rs,[ac(i) for i in range(n)]),hcm("back",10001,[{"match":{"prefix":"/"},"direct_response":{"status":200,"body":{"inline_string":"ok"}}}],[])],"clusters":[{"name":"b","type":"STATIC","connect_timeout":"1s","load_assignment":{"cluster_name":"b","endpoints":[{"lb_endpoints":[{"endpoint":{"address":{"socket_address":{"address":"127.0.0.1","port_value":10001}}}}]}]}}]}}
def sh(*a): return subprocess.run(a,capture_output=True,text=True,check=True).stdout.strip()
def cpu(pid):
    f=open(f'/proc/{pid}/stat').read().rsplit(')',1)[1].split(); return (int(f[11])+int(f[12]))/HZ
def rss(pid): return next(int(l.split()[1])/1024 for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS'))
print('round filters idle_cpu_% rss_MB cpu_us_per_request p50_ms p99_ms ok requests',flush=True)
for rnd in (1,2,3,4):
    for n in (0,1,100,500,2000):
        json.dump(cfg(n),open('/tmp/e.json','w')); os.chmod('/tmp/e.json',0o644)
        c=sh('docker','run','-d','--network','host','-v','/tmp/e.json:/e.json',IMG,'envoy','-c','/e.json','--concurrency','2','-l','error')
        for _ in range(100):
            try: urllib.request.urlopen('http://localhost:19000/ready',timeout=1); break
            except Exception: time.sleep(.2)
        else: print(sh('docker','logs',c)); sys.exit('envoy did not start')
        pid=sh('docker','inspect','-f','{{.State.Pid}}',c)
        # 60 requests to every route finish its first measurement, so that its timer runs.
        h=http.client.HTTPConnection('localhost',10000)
        for i in range(n):
            for _ in range(60): h.request('GET',f'/r{i}/'); x=h.getresponse(); x.read(); assert x.status==200
        h.close(); time.sleep(3)
        a=cpu(pid); time.sleep(20); idle=(cpu(pid)-a)/20*100; m=rss(pid)
        a=cpu(pid); sh('docker','run','--rm','--network','host','-v','/tmp:/out','--user','0','fortio/fortio:latest','load','-allow-initial-errors','-qps','2000','-c','2','-t','15s','-json','/out/f.json','http://localhost:10000/r0/'); used=cpu(pid)-a
        d=json.load(open('/tmp/f.json')); h=d['DurationHistogram']; q={p['Percentile']:p['Value']*1000 for p in h['Percentiles']}
        print(rnd,n,f"{idle:.2f} {m:.0f} {(used-idle/100*15)/h['Count']*1e6:.1f} {q[50]:.3f} {q[99]:.3f} {d['RetCodes'].get('200',0)} {h['Count']}",flush=True)
        sh('docker','rm','-f',c)
