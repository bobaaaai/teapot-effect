// 2D Lagrangian free-surface SPH, mm, ms, unit depth. No global mutable state.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define MAX 4096
#define B 96
#define S 2.4f
#define PI 3.141592653589793
typedef struct {float x,y,u,v,ax,ay,n; int link,passed;} Point;
typedef struct {int i,j; float x,y,w,core;} Pair;
typedef struct {float d,x,y;} Wall;
static float weight(float r){
    float z=1-r/S;
    return z*z*z*z*(1+4*r/S);
}
static Wall distance_to_wall(float x,float y,const Wall *map){
    if(!map || x < -7.9f) return (Wall){-y,0,-1};
    if(x>9.9f || y < -1.9f) return (Wall){9,0,0};
    int i=(int)((x+8)*20+.5f),j=(int)((y+2)*20+.5f);
    Wall a=map[j*361+i];
    a.d+=a.x*(x+8-i*.05f)+a.y*(y+2-j*.05f);
    return a;
}
// Connected liquid interval at the cut. Ignore gaps only up to the particle spacing tolerance.
static float wet_end(Point *p,int n,float d) {
    float hi=-.5f*d,old;
    do{
        old=hi;
        for(int i=0;i<n;i++)
            if(fabsf(p[i].y-10)<.8f*d && p[i].x<=hi+1.55f*d && p[i].x>hi)
                hi=p[i].x;
    }while(hi>old);
    return hi;
}
#ifdef _WIN32
__declspec(dllexport)
#endif
int simulate(const Wall *map, double *par,int *counts,const char *path){
    float d=par[0],dt=par[1],U=par[2],tilt=par[3]*PI/180,adh=par[4],art=par[5];
    int steps=par[6],stride=par[7],drop=!map;
    float gx=drop?0:.00981f*sinf(tilt),gy=drop?0:.00981f*cosf(tilt);
    float nu=.001f/998*1000, cap=.072f/998*1000/d; // nu mm2/ms, cap (mm/ms)^2
    float norm=0,loss=0,beta=.26f,other=0,sp=0,sc=0;
    for(int i=-2;i<=2;i++) for(int j=-2;j<=2;j++){
        float r=sqrtf(i*i+j*j);
        if(r<S){
            float z=1-r/S,b=1-r*r/(S*S);
            norm+=weight(r);other+=b*b*b;
            sp+=20*z*z*z*i*i;sc+=6*b*b*i*i;
        }
    }
    float ratio=(sp/norm)/(sc/other);
    for(int row=0;row<2;row++){
        float miss=0;
        for(int i=-2;i<=2;i++) for(int j=row+1;j<=2;j++){
            float r=sqrtf(i*i+j*j);
            if(r<S){
                float b=1-r*r/(S*S);
                miss+=weight(r)/norm;
                loss+=ratio*b*b*b/other;
            }
        }
        loss+=miss>beta ? -.5f*beta : .5f*miss*miss/beta-miss;
    }
    float A=cap/loss, h=S*d, grad=20/(norm*h*h);
    Point *p=calloc(MAX,sizeof(Point));
    Pair *pairs=malloc(MAX*24*sizeof(Pair));
    FILE *f=path?fopen(path,"wb"):NULL;
    int err=0,n=0,head[B*B];
    if(path&&!f){err=-1;goto end;}
    int rows=lroundf(3/d);
    float feed=-25;
    if(drop){
        for(int i=-rows*2;i<rows*2;i++)for(int j=0;j<rows*2;j++){
            float x=(i+.5f)*d,y=-(j+.5f)*d;
            if(x*x+y*y<25) p[n++]=(Point){x,y};
        }
    }else{
        for(float x=feed;x< -5.0f;x+=d)
            for(int j=0;j<rows;j++)p[n++]=(Point){x,-d*(j+.5f),U};
    }
    for(int step=0;step<=steps;step++){
        if(f && !(step%stride)){
            fwrite(&n,4,1,f);
            for(int i=0;i<n;i++)fwrite(p+i,4,4,f);
        }
        if(step==steps)break;
        int np=0;
        for(int i=0;i<B*B;i++)head[i]=-1;
        for(int i=0;i<n;i++){
            Point *a=p+i;
            a->ax=gx;a->ay=gy;a->n=1;
            int k=(int)((a->x+32)/h)+B*(int)((a->y+24)/h);
            if(k<B+1 || k>=B*(B-1)-1){err=-2;goto end;}
            for(int q=k-B;q<=k+B;q+=B)for(int b=q-1;b<=q+1;b++)
                for(int j=head[b];j>=0;j=p[j].link){
                    float x=a->x-p[j].x,y=a->y-p[j].y,r2=x*x+y*y;
                    if(r2>=h*h)continue;
                    float r=sqrtf(r2)/h,z=1-r,w=z*z*z,den=w*z*(1+4*r);
                    a->n+=den;p[j].n+=den;
                    if(np>=MAX*24){err=-3;goto end;}
                    pairs[np++]=(Pair){i,j,x,y,w*grad, -12*ratio*A/(other*h*h)*(1-r*r)*(1-r*r)+10*cap/(d*d)*fmaxf(0,.96f/fmaxf(.01f,r*S)-1)};
                }
            a->link=head[k];head[k]=i;
        }
        for(int i=0;i<n;i++)p[i].n=A*fmaxf(0,1+(p[i].n/norm-1)/beta);
        for(Pair *l=pairs;l<pairs+np;l++){
            Point *a=p+l->i,*b=p+l->j;
            float x=l->x,y=l->y,u=a->u-b->u,v=a->v-b->v;
            float proj=(u*x+v*y)/(x*x+y*y+.01f*h*h);
            float P=a->n+b->n-art*d*proj;
            float fx=l->core*x+l->w*(x*P-2*nu*u),fy=l->core*y+l->w*(y*P-2*nu*v);
            a->ax+=fx; a->ay+=fy;b->ax-=fx;b->ay-=fy;
        }
        float wet=-100;
        for(int i=0;i<n;i++){
            Point *a=p+i;
            if(!drop && a->x< -12){a->x+=U*dt;continue;}
            Wall w=distance_to_wall(a->x,a->y,map);
            if(w.d<3*d){
                float s=fmaxf(0,(w.d/d-.5f)/2.5f);
                // Compact attraction potential proportional to -(1-s^2)^2.
                float acc=-adh*cap*4*s*(1-s*s)/(2.5f*d*(1+.7056f+.1296f));
                a->ax+=acc*w.x;a->ay+=acc*w.y;
                float drag=nu/(d*d)*fmaxf(0,2-2*w.d/d);
                a->ax-=drag*a->u;a->ay-=drag*a->v;
            }
            a->u+=a->ax*dt;a->v+=a->ay*dt;
            if(drop){a->u*=1-.08f*dt;a->v*=1-.08f*dt;}
            float vn=a->u*w.x+a->v*w.y;
            if(w.d+vn*dt<.5f*d){
                float dv=(.5f*d-w.d)/dt-vn;
                a->u+=dv*w.x;a->v+=dv*w.y;
            }
            a->x+=a->u*dt;a->y+=a->v*dt;
            if(!drop && a->x< -12){a->x=-12;a->u=U;}
            if(!drop && a->x< -9 && a->y< -3+.5f*d){a->y=-3+.5f*d;a->v=fmaxf(0,a->v);}
            if(!isfinite(a->x+a->y)||fabsf(a->u)+fabsf(a->v)>12 || a->y< -20 || a->x< -26){err=-4;goto end;}
        }
        for(int i=n-1;i>=0;i--){
            Point *a=p+i;
            if(!drop && !a->passed && (a->y>=10 || a->x>=20)){
                if(wet==-100)wet=wet_end(p,n,d);
                int attached=a->y>=10 && a->x<=wet;
                counts[2*(step/stride)+attached]++;
                a->passed=1;
            }
            if(a->y>=13 || a->x>=20)p[i]=p[--n];
        }
        if(!drop && (feed+=U*dt)>=-25+d){
            feed-=d;
            if(n+rows>=MAX){err=-5;goto end;}
            for(int j=0;j<rows;j++)p[n++]=(Point){feed,-d*(j+.5f),U};
        }
    }
end:
    if(f && fclose(f))err=-6;
    free(p);free(pairs);
    return err;
}

