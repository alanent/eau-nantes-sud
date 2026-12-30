import{Color as w,FrontSide as G,HalfFloatType as X,Matrix4 as S,Mesh as J,PerspectiveCamera as K,Plane as O,ShaderMaterial as Q,UniformsLib as b,UniformsUtils as T,Vector3 as a,Vector4 as P,WebGLRenderTarget as Y}from"three";class Z extends J{constructor(W,e={}){super(W),this.isWater=!0;const l=this,N=e.textureWidth!==void 0?e.textureWidth:512,z=e.textureHeight!==void 0?e.textureHeight:512,F=e.clipBias!==void 0?e.clipBias:0,C=e.alpha!==void 0?e.alpha:1,R=e.time!==void 0?e.time:0,L=e.waterNormals!==void 0?e.waterNormals:null,k=e.sunDirection!==void 0?e.sunDirection:new a(.70707,.70707,0),U=new w(e.sunColor!==void 0?e.sunColor:16777215),j=new w(e.waterColor!==void 0?e.waterColor:8355711),_=e.eye!==void 0?e.eye:new a(0,0,0),E=e.distortionScale!==void 0?e.distortionScale:20,V=e.side!==void 0?e.side:G,A=e.fog!==void 0?e.fog:!1,u=new O,s=new a,c=new a,M=new a,d=new S,x=new a(0,0,-1),n=new P,f=new a,p=new a,v=new P,g=new S,r=new K,y=new Y(N,z,{type:X}),h={name:"MirrorShader",uniforms:T.merge([b.fog,b.lights,{normalSampler:{value:null},mirrorSampler:{value:null},alpha:{value:1},time:{value:0},size:{value:1},distortionScale:{value:20},textureMatrix:{value:new S},sunColor:{value:new w(8355711)},sunDirection:{value:new a(.70707,.70707,0)},eye:{value:new a},waterColor:{value:new w(5592405)}}]),vertexShader:`
				uniform mat4 textureMatrix;

				varying vec4 mirrorCoord;
				varying vec4 worldPosition;

				#include <common>
				#include <fog_pars_vertex>
				#include <shadowmap_pars_vertex>
				#include <logdepthbuf_pars_vertex>

				void main() {
					mirrorCoord = modelMatrix * vec4( position, 1.0 );
					worldPosition = mirrorCoord.xyzw;
					mirrorCoord = textureMatrix * mirrorCoord;
					vec4 mvPosition =  modelViewMatrix * vec4( position, 1.0 );
					gl_Position = projectionMatrix * mvPosition;

				#include <beginnormal_vertex>
				#include <defaultnormal_vertex>
				#include <logdepthbuf_vertex>
				#include <fog_vertex>
				#include <shadowmap_vertex>
			}`,fragmentShader:`
				uniform sampler2D mirrorSampler;
				uniform float alpha;
				uniform float time;
				uniform float size;
				uniform float distortionScale;
				uniform sampler2D normalSampler;
				uniform vec3 sunColor;
				uniform vec3 sunDirection;
				uniform vec3 eye;
				uniform vec3 waterColor;

				varying vec4 mirrorCoord;
				varying vec4 worldPosition;

				vec4 getNoise( vec2 uv ) {
					vec2 uv0 = uv * ( 1.0 / 103.0 ) + time * vec2( 1.0 / 17.0, 1.0 / 29.0 );
					vec2 uv1 = uv * ( 1.0 / 107.0 ) - time * vec2( - 1.0 / 19.0, 1.0 / 31.0 );
					vec2 uv2 = uv * vec2( 1.0 / 8907.0, 1.0 / 9803.0 ) + time * vec2( 1.0 / 101.0, 1.0 / 97.0 );
					vec2 uv3 = uv * vec2( 1.0 / 1091.0, 1.0 / 1027.0 ) - time * vec2( 1.0 / 109.0, - 1.0 / 113.0 );
					vec4 noise = texture2D( normalSampler, uv0 ) +
						texture2D( normalSampler, uv1 ) +
						texture2D( normalSampler, uv2 ) +
						texture2D( normalSampler, uv3 );
					return noise * 0.5 - 1.0;
				}

				void sunLight( const vec3 surfaceNormal, const vec3 eyeDirection, float shiny, float spec, float diffuse, inout vec3 diffuseColor, inout vec3 specularColor ) {
					vec3 reflection = reflect( - sunDirection, surfaceNormal );
					float direction = max( 0.0, dot( eyeDirection, reflection ) );
					specularColor += pow( direction, shiny ) * sunColor * spec;
					diffuseColor += max( dot( sunDirection, surfaceNormal ), 0.0 ) * sunColor * diffuse;
				}

				#include <common>
				#include <packing>
				#include <bsdfs>
				#include <fog_pars_fragment>
				#include <logdepthbuf_pars_fragment>
				#include <lights_pars_begin>
				#include <shadowmap_pars_fragment>
				#include <shadowmask_pars_fragment>

				void main() {

					#include <logdepthbuf_fragment>
					vec4 noise = getNoise( worldPosition.xz * size );
					vec3 surfaceNormal = normalize( noise.xzy * vec3( 1.5, 1.0, 1.5 ) );

					vec3 diffuseLight = vec3(0.0);
					vec3 specularLight = vec3(0.0);

					vec3 worldToEye = eye - worldPosition.xyz;
					float invDistance = inversesqrt( dot( worldToEye, worldToEye ) );
					vec3 eyeDirection = worldToEye * invDistance;
					sunLight( surfaceNormal, eyeDirection, 100.0, 2.0, 0.5, diffuseLight, specularLight );

					vec2 viewRight = vec2( viewMatrix[ 0 ][ 0 ], viewMatrix[ 2 ][ 0 ] );
					vec2 normalTilt = vec2(
						surfaceNormal.x * viewRight.x + surfaceNormal.z * viewRight.y,
						surfaceNormal.z * viewRight.x - surfaceNormal.x * viewRight.y
					);
					vec2 distortion = - normalTilt * ( 0.001 + invDistance ) * distortionScale;
					vec3 reflectionSample = vec3( texture2D( mirrorSampler, mirrorCoord.xy / mirrorCoord.w + distortion ) );

					float theta = max( dot( eyeDirection, surfaceNormal ), 0.0 );
					float oneMinusTheta = 1.0 - theta;
					float oneMinusTheta2 = oneMinusTheta * oneMinusTheta;
					float reflectance = 0.02 + 0.98 * ( oneMinusTheta2 * oneMinusTheta2 * oneMinusTheta );
					vec3 scatter = theta * waterColor;
					float shadowMask = getShadowMask();
					vec3 albedo = mix( ( diffuseLight * 0.3 + scatter ) * shadowMask, reflectionSample + specularLight * shadowMask, reflectance );
					vec3 outgoingLight = albedo;
					gl_FragColor = vec4( outgoingLight, alpha );

					#include <tonemapping_fragment>
					#include <colorspace_fragment>
					#include <fog_fragment>	
				}`},o=new Q({name:h.name,uniforms:T.clone(h.uniforms),vertexShader:h.vertexShader,fragmentShader:h.fragmentShader,transparent:C<1,lights:!0,side:V,fog:A});o.uniforms.mirrorSampler.value=y.texture,o.uniforms.textureMatrix.value=g,o.uniforms.alpha.value=C,o.uniforms.time.value=R,o.uniforms.normalSampler.value=L,o.uniforms.sunColor.value=U,o.uniforms.waterColor.value=j,o.uniforms.sunDirection.value=k,o.uniforms.distortionScale.value=E,o.uniforms.eye.value=_,l.material=o,l.onBeforeRender=function(t,B,m){if(c.setFromMatrixPosition(l.matrixWorld),M.setFromMatrixPosition(m.matrixWorld),d.extractRotation(l.matrixWorld),s.set(0,0,1),s.applyMatrix4(d),f.subVectors(c,M),f.dot(s)>0)return;f.reflect(s).negate(),f.add(c),d.extractRotation(m.matrixWorld),x.set(0,0,-1),x.applyMatrix4(d),x.add(M),p.subVectors(c,x),p.reflect(s).negate(),p.add(c),r.position.copy(f),r.up.set(0,1,0),r.up.applyMatrix4(d),r.up.reflect(s),r.lookAt(p),r.far=m.far,r.updateMatrixWorld(),r.projectionMatrix.copy(m.projectionMatrix),g.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1),g.multiply(r.projectionMatrix),g.multiply(r.matrixWorldInverse),u.setFromNormalAndCoplanarPoint(s,c),u.applyMatrix4(r.matrixWorldInverse),n.set(u.normal.x,u.normal.y,u.normal.z,u.constant);const i=r.projectionMatrix;v.x=(Math.sign(n.x)+i.elements[8])/i.elements[0],v.y=(Math.sign(n.y)+i.elements[9])/i.elements[5],v.z=-1,v.w=(1+i.elements[10])/i.elements[14],n.multiplyScalar(2/n.dot(v)),i.elements[2]=n.x,i.elements[6]=n.y,i.elements[10]=n.z+1-F,i.elements[14]=n.w,_.setFromMatrixPosition(m.matrixWorld);const H=t.getRenderTarget(),q=t.xr.enabled,I=t.shadowMap.autoUpdate;l.visible=!1,t.xr.enabled=!1,t.shadowMap.autoUpdate=!1,t.setRenderTarget(y),t.state.buffers.depth.setMask(!0),t.autoClear===!1&&t.clear(),t.render(B,r),l.visible=!0,t.xr.enabled=q,t.shadowMap.autoUpdate=I,t.setRenderTarget(H);const D=m.viewport;D!==void 0&&t.state.viewport(D)},this.dispose=()=>{super.dispose(),y.dispose(),l.material.dispose()}}}export{Z as Water};
