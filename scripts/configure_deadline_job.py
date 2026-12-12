"""Install the authenticated per-minute server deadline sweep using the web runtime.

Dry-run by default; --apply requires SOPLAT_PROD_WRITE=1. No credentials are
printed or written to files. Rollback: pause soplat-deadline-schedule; the
immutable submissions already created are retained.
"""
import argparse,json,os,subprocess
import yaml
PROJECT='video-agent-493605';REGION='us-central1';JOB='soplat-deadlines';SCHEDULE='soplat-deadline-schedule'


def command(*args):
    return subprocess.check_output(['gcloud',*args,'--project',PROJECT],text=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
    service=json.loads(command('run','services','describe','soplat-web','--region',REGION,'--format=json'))
    template=service['spec']['template'];spec=template['spec'];ready=service['status']['latestReadyRevisionName']
    revision=json.loads(command('run','revisions','describe',ready,'--region',REGION,'--format=json'))
    image=revision['status']['imageDigest']
    # Run exactly the ready image, never an unverified mutable tag.
    container={'image':image,'command':['python'],'args':['-m','scripts.finalize_expired_attempts','--apply'],
        'env':[e for e in spec['containers'][0].get('env',[]) if e['name'] != 'SOPLAT_PROD_WRITE'] + [{'name':'SOPLAT_PROD_WRITE','value':'1'}],'resources':{'limits':{'cpu':'1','memory':'1Gi'}}}
    annotations={k:v for k,v in template.get('metadata',{}).get('annotations',{}).items()if k in {
        'run.googleapis.com/cloudsql-instances','run.googleapis.com/vpc-access-connector','run.googleapis.com/vpc-access-egress'}}
    annotations['run.googleapis.com/execution-environment']='gen2'
    account=spec.get('serviceAccountName')or '696895430749-compute@developer.gserviceaccount.com'
    job={'apiVersion':'run.googleapis.com/v1','kind':'Job','metadata':{'name':JOB},'spec':{'template':{
        'metadata':{'annotations':annotations},'spec':{'taskCount':1,'parallelism':1,'template':{'spec':{
            'containers':[container],'serviceAccountName':account,'maxRetries':1,'timeoutSeconds':'600'}}}}}}
    print(json.dumps({'job':JOB,'schedule':'* * * * *','image':image,'runtime_revision':ready,'apply':a.apply}))
    if not a.apply:return
    if os.getenv('SOPLAT_PROD_WRITE')!='1':raise SystemExit('Requires SOPLAT_PROD_WRITE=1')
    subprocess.run(['gcloud','run','jobs','replace','-','--project',PROJECT,'--region',REGION,'--quiet'],input=yaml.safe_dump(job),text=True,check=True)
    existing=json.loads(command('scheduler','jobs','list','--location',REGION,'--format=json'))
    action='update' if any(j['name'].endswith('/'+SCHEDULE)for j in existing)else'create'
    command('scheduler','jobs',action,'http',SCHEDULE,'--location',REGION,
        '--schedule','* * * * *','--uri',f'https://run.googleapis.com/v2/projects/{PROJECT}/locations/{REGION}/jobs/{JOB}:run',
        '--http-method','POST','--oauth-service-account-email',account,
        '--oauth-token-scope','https://www.googleapis.com/auth/cloud-platform','--attempt-deadline','30s','--quiet')


if __name__=='__main__':main()
