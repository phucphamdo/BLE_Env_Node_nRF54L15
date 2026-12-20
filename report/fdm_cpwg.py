import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
def z0(er=4.5, h_mm=1.53, t_mm=0.03556, W_mm=0.62, S_mm=0.20, mask=True, m_mm=0.02, er_m=3.8, X=4.0, Y=4.0):
    dx=t_mm/3.0
    jh=round(h_mm/dx); jt=3; jm=max(1,round(m_mm/dx))
    iw=round((W_mm/2)/dx); isg=round(S_mm/dx)
    nx=round(X/dx); ny=jh+jt+jm+round(Y/dx)
    E=np.ones((nx,ny))                       # eps theo ô (i,j)
    E[:, :jh]=er
    if mask:
        E[:, jh:jh+jt+jm]=er_m               # solder mask lấp khe và phủ trên đồng
    nodes=(nx+1)*(ny+1); idx=lambda i,j: i*(ny+1)+j
    I,J=np.meshgrid(np.arange(nx+1),np.arange(ny+1),indexing='ij')
    # eps cạnh ngang giữa (i,j)-(i+1,j): ô (i,j-1),(i,j)
    Ep=np.pad(E,((0,0),(1,1)),mode='edge'); eh=0.5*(Ep[:,:-1]+Ep[:,1:])   # shape (nx, ny+1)
    # eps cạnh dọc giữa (i,j)-(i,j+1): ô (i-1,j),(i,j) ; i=0 đối xứng
    Eq=np.pad(E,((1,1),(0,0)),mode='edge'); ev=0.5*(Eq[:-1,:]+Eq[1:,:])   # shape (nx+1, ny)
    ev=ev.copy(); ev[0,:]*=0.5       # cạnh dọc nằm trên mặt đối xứng chỉ tính nửa
    rows=[];cols=[];vals=[]
    a=idx(I[:-1,:],J[:-1,:]).ravel(); b=idx(I[1:,:],J[1:,:]).ravel(); w=eh.ravel()
    rows+= [a,b]; cols+=[b,a]; vals+=[w,w]
    a2=idx(I[:,:-1],J[:,:-1]).ravel(); b2=idx(I[:,1:],J[:,1:]).ravel(); w2=ev.ravel()
    rows+= [a2,b2]; cols+=[b2,a2]; vals+=[w2,w2]
    r=np.concatenate(rows); c=np.concatenate(cols); v=np.concatenate(vals)
    Aoff=sp.coo_matrix((-v,(r,c)),shape=(nodes,nodes)).tocsr()
    deg=-np.asarray(Aoff.sum(axis=1)).ravel()
    A=Aoff+sp.diags(deg)
    # Dirichlet
    phi=np.zeros(nodes); known=np.zeros(nodes,bool)
    known[idx(I[:,0],J[:,0])]=True                                   # mặt phẳng GND dưới
    known[idx(I[nx,:],J[nx,:])]=True; known[idx(I[:,ny],J[:,ny])]=True
    cu=(J>=jh)&(J<=jh+jt)
    sig=cu&(I<=iw); gnd=cu&(I>=iw+isg)
    known[idx(I[sig],J[sig])]=True; phi[idx(I[sig],J[sig])]=1.0
    known[idx(I[gnd],J[gnd])]=True
    # nếu mask phủ trên đồng thì không ảnh hưởng điều kiện biên (đồng là điểm Dirichlet)
    U=np.where(~known)[0]; K=np.where(known)[0]
    rhs=-A[U][:,K]@phi[K]
    phi[U]=spl.spsolve(A[U][:,U].tocsc(),rhs)
    def cap(eps_e):
        pass
    # năng lượng: tổng eps*(dphi)^2 trên các cạnh (trừ cạnh nằm trong đồng)
    dh=(phi[idx(I[1:,:],J[1:,:])]-phi[idx(I[:-1,:],J[:-1,:])])
    dv=(phi[idx(I[:,1:],J[:,:-1]+1)]-phi[idx(I[:,:-1],J[:,:-1])])
    Cn=2*(np.sum(eh*dh.reshape(eh.shape)**2)+np.sum(ev*dv.reshape(ev.shape)**2))   # nhân 2 vì nửa miền
    return Cn
eps0=8.8541878128e-12; c0=299792458.0
def solve(**kw):
    C=eps0*z0(**kw)
    kw0=dict(kw); kw0['er']=1.0; kw0['er_m']=1.0
    C0=eps0*z0(**kw0)
    return 1/(c0*np.sqrt(C*C0)), C/C0
if __name__=="__main__":
    for mask in (False,True):
        Z,ee=solve(mask=mask); print(f"mask={mask}: Z0={Z:.2f} ohm  eeff={ee:.3f}")
