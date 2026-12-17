"""Low-Mach D2Q9 channel flow with a voxelized circular obstacle."""

import numpy as np

DIRECTIONS = ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1),
              (1, 1), (-1, 1), (-1, -1), (1, -1))
OPPOSITE = (0, 3, 4, 1, 2, 7, 8, 5, 6)
WEIGHTS = (4/9, 1/9, 1/9, 1/9, 1/9, 1/36, 1/36, 1/36, 1/36)


class ObstacleFlow:
    """BGK collision, halfway bounce-back and Zou-He inlet/outlet."""

    def __init__(self, solid: np.ndarray, mean_speed: float, viscosity: float):
        self.solid = solid
        ny, _ = solid.shape
        y = (np.arange(ny)+.5)/ny
        self.inlet = 6*mean_speed*y*(1-y)
        self.tau = .5+3*viscosity
        if self.tau < .53 or self.tau > 2:
            raise ValueError("Relaxation time outside [0.53, 2]. Adjust grid or Reynolds number.")
        self.blocked = []
        for cx, cy in DIRECTIONS:
            blocked = np.roll(solid, (-cy, -cx), axis=(0, 1))
            if cy:
                blocked[-1 if cy > 0 else 0] = True
            self.blocked.append(blocked & ~solid)
        u = np.broadcast_to(self.inlet[:, None], solid.shape).copy()
        u[solid] = 0
        self.f = self.equilibrium(np.ones_like(u), u, np.zeros_like(u))

    @staticmethod
    def equilibrium(rho, u, v):
        speed2 = u*u+v*v
        return np.stack([w*rho*(1+3*(cx*u+cy*v)+4.5*(cx*u+cy*v)**2-1.5*speed2)
                         for (cx, cy), w in zip(DIRECTIONS, WEIGHTS, strict=True)])

    def fields(self):
        f = self.f
        rho = f.sum(axis=0)
        if not np.all(np.isfinite(rho)) or np.any(rho <= 0):
            raise ValueError("Channel simulation became unstable")
        u = (f[1]+f[5]+f[8]-f[3]-f[6]-f[7])/rho
        v = (f[2]+f[5]+f[6]-f[4]-f[7]-f[8])/rho
        u[self.solid] = v[self.solid] = 0
        return rho, u, v

    def step(self) -> tuple[float, float, float]:
        """Advance and return net inlet, outlet and storage masses in lattice units."""
        rho, u, v = self.fields()
        post = self.f+(self.equilibrium(rho, u, v)-self.f)/self.tau
        f = np.empty_like(post)
        for i, (cx, cy) in enumerate(DIRECTIONS):
            f[i] = np.roll(np.where(self.blocked[i] | self.solid, 0, post[i]),
                           (cy, cx), axis=(0, 1))
        inlet, outlet = 0., 0.
        for i, (cx, _) in enumerate(DIRECTIONS):
            if cx:
                edge = 0 if cx < 0 else -1
                escaped = post[i, ~self.blocked[i][:, edge], edge].sum()
                if cx < 0:
                    inlet -= escaped
                else:
                    outlet += escaped
                f[i, :, -1 if cx < 0 else 0] = 0
        for i, opposite in enumerate(OPPOSITE):
            f[opposite, self.blocked[i]] = post[i, self.blocked[i]]
        f[:, self.solid] = np.asarray(WEIGHTS)[:, None]
        # Reconstruct incoming populations at open ends. Outlet density 1
        # fixes gauge pressure at zero and transverse velocity at zero.
        left = f[:, :, 0]
        inlet -= left[[1, 5, 8]].sum()
        rho_l = (left[0]+left[2]+left[4]+2*(left[3]+left[6]+left[7]))/(1-self.inlet)
        momentum = rho_l*self.inlet
        left[1] = left[3]+2*momentum/3
        left[5] = left[7]+(left[4]-left[2])/2+momentum/6
        left[8] = left[6]+(left[2]-left[4])/2+momentum/6
        inlet += left[[1, 5, 8]].sum()
        right = f[:, :, -1]
        outlet += right[[3, 6, 7]].sum()
        momentum = right[0]+right[2]+right[4]+2*(right[1]+right[5]+right[8])-1
        right[3] = right[1]-2*momentum/3
        right[6] = right[8]+(right[4]-right[2])/2-momentum/6
        right[7] = right[5]+(right[2]-right[4])/2-momentum/6
        outlet -= right[[3, 6, 7]].sum()
        storage = (f[:, ~self.solid]-self.f[:, ~self.solid]).sum()
        self.f = f
        return float(inlet), float(outlet), float(storage)
