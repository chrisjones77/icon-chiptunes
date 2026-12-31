#include <metal_stdlib>
using namespace metal;
float can(float3 p,float r,float h){return max(length(p.xz)-r,abs(p.y)-h);}
float pipe(float3 p,float3 a,float3 b,float r){
 float3 v=b-a,q=p-a;return length(q-v*clamp(dot(q,v)/dot(v,v),0.,1.))-r;
}
float box(float3 p,float3 d){float3 v=abs(p)-d;return max(max(v.x,v.y),v.z);}
void add(thread float2 &s,float d,float id){if(d<s.x)s=float2(d,id);}
float2 scene(float3 p,float4 k){
 float2 s=float2(p.y,0);
 float3 q=p-float3(.6,0,0);
 float r=length(q.xz);
 add(s,can(q-float3(0,.16,0),1.39,.16),1);
 add(s,can(q-float3(0,.36,0),1.26,.08),2);
 float y=q.y-1.66;
 add(s,max(max(abs(r-1.18)-.045,abs(y)-1.25),q.z+.26),1);
 add(s,max(abs(r-1.19)-.075,abs(y-1.27)-.06),2);
 add(s,max(abs(r-1.19)-.052,abs(y-1.)-.014),5);
 float waves=.016*sin(6*q.x+k.z*3)*sin(8*q.z-k.z*2);
 float top=.44+2.46*k.x+waves;
 add(s,max(r-1.135,max(.42-q.y,q.y-top)),3);
 float3 m=p-float3(-1.94,.56,.24);
 add(s,box(m+float3(0,.34,0),float3(.33,.14,.40)),2);
 add(s,box(m+float3(0,.43,0),float3(.72,.12,.55)),1);
 add(s,can(m.xzy,.39,.60),4);
 add(s,can(m.xzy-float3(0,.60,0),.33,.045),2);
 add(s,can(m.xzy-float3(0,.66,0),.255,.024),1);
 float a=k.w;
 float2 rotor=float2(cos(a)*m.x-sin(a)*m.y,sin(a)*m.x+cos(a)*m.y);
 add(s,box(float3(rotor,m.z-.7),float3(.216,.038,.022)),5);
 add(s,box(float3(rotor,m.z-.7),float3(.038,.216,.022)),5);
 add(s,pipe(p,float3(-1.94,.56,-.32),float3(-1.94,.56,-.91),.123),2);
 add(s,pipe(p,float3(-1.94,.56,-.91),float3(-1.94,3.43,-.91),.12),4);
 add(s,pipe(p,float3(-1.94,3.43,-.91),float3(.39,3.43,-.29),.12),4);
 add(s,pipe(p,float3(.39,3.43,-.29),float3(.39,3.06,-.29),.12),2);
 if(k.y>0.5)add(s,pipe(p,float3(.39,3.06,-.29),float3(.39,top,-.29),.074+.009*sin(p.y*18+k.z*8)),6);
 if(k.y>1.5){
  add(s,pipe(p,float3(1.31,2.91,.78),float3(1.57,2.73,1.12),.12),6);
  add(s,pipe(p,float3(1.57,2.73,1.12),float3(1.57,.04,1.12),.11+.023*sin(11*p.y+11*k.z)),6);
  add(s,can(p-float3(1.57,.021,1.12),.65+.035*sin(10*k.z),.02),3);
 }
 add(s,pipe(p,float3(.9,.57,.69),float3(2.36,.57,1.38),.11),2);
 add(s,pipe(p,float3(2.36,.57,1.38),float3(2.36,0,1.38),.11),4);
 add(s,can(q-float3(1.2,3.03,0),.105,.18),k.x>=.9?7:6);
 return s;
}
kernel void tank(texture2d<float,access::write> out [[texture(0)]],constant float4& k [[buffer(0)]],uint2 ij [[thread_position_in_grid]]){
 float2 uv=(float2(ij)+.5-float2(320,240))/96.;
 float3 ray=normalize(float3(-.36,-.40,-1)),right=normalize(cross(ray,float3(0,1,0))),up=cross(right,ray);
 float3 p=float3(-.1,1.64,0)+right*uv.x-up*uv.y-ray*7;
 float2 h;
 for(int i=0;i<98;i++){h=scene(p,k);if(h.x<.0018)break;p+=ray*h.x;}
 float2 e=float2(.003,0);
 float3 n=normalize(float3(scene(p+e.xyy,k).x,scene(p+e.yxy,k).x,scene(p+e.yyx,k).x)-h.x);
 float3 light=normalize(float3(-.5,.94,.4));
 float shade=1;
 for(float d=.03;d<4.;){float gap=scene(p+n*.009+light*d,k).x; shade=min(shade,8*gap/d);if(shade<.02)break;d+=max(gap,.035);}
 shade=clamp(shade,.0,1.);
 float3 colors[]={float3(.072,.135,.18),float3(.18,.31,.4),float3(.72,.83,.87),float3(.025,.7,.79),float3(.92,.37,.115),float3(1,.75,.24),float3(.41,1,.91),float3(1,.16,.05)};
 int id=int(h.y);
 float3 c=colors[id];
 if(id==0){
 float2 g=abs(fract(p.xz*2)-.5);
 c+=.065*(1-smoothstep(.0,.025,min(g.x,g.y)));
 c*=1.-smoothstep(3.,7.,length(p.xz));
 }
 if(id==3){
 c*=.58+.38*p.y+.06*sin(28*p.y+sin(p.x*9+k.z*2));
 if(n.y>.5)c+=float3(.11,.23,.17);
 }
 c=c*(.39+max(0.,dot(light,n))*(.22+.58*shade))+.48*pow(max(dot(reflect(ray,n),light),0.),32.)*shade;
 if(id==6||id==7)c=colors[id];
 out.write(float4(c,1),ij);
}
