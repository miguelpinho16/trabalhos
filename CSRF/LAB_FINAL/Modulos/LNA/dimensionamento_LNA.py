import sympy as sp
import numpy as np

# ---------- Dados do enunciado ----------
freq = 868e6
w0   = 2*np.pi*freq
Rs   = 50            # parte real pretendida
Vdd  = 1.2
Lmin = 60e-9         # confirmar no PDK
Q    = 7
Cp   = 10e-15        # parasita de cada bobina (entra no tanque de saída)

# ---------- Valores assumidos ----------
Id     = 2e-3
gm_Id  = 15              # S/A, inversão moderada (confirmar no PDK)
gm_val = gm_Id*Id        # 30 mS
Ct_val = 1.8e-12         # Ct = Cgs + Cex
Cb_val = 20e-12          # bloqueio DC (>> Ct)
P      = Vdd*Id

# ---------- Símbolos ----------
gm, Ls, Lg, Ct, Cb = sp.symbols('gm Ls Lg Ct Cb', positive=True)

# ---------- Adaptação de impedância ----------
eq_re = sp.Eq(gm*Ls/Ct + w0*(Ls + Lg)/Q, Rs)                    # Re{Zin} = 50
eq_im = sp.Eq(w0*(Ls + Lg) - 1/(w0*Ct) - 1/(w0*Cb), 0)          # Im{Zin} = 0

sol = sp.solve([eq_re, eq_im], [Ls, Lg], dict=True)[0]

valores = {gm: gm_val, Ct: Ct_val, Cb: Cb_val}
Ls_val = float(sol[Ls].subs(valores))
Lg_val = float(sol[Lg].subs(valores))

# ---------- Grandezas derivadas ----------
Ceq     = Ct_val*Cb_val/(Ct_val + Cb_val)
Ceq_min = 1/(w0*Rs*Q)                 # condição de existência
wT      = gm_val/Ct_val
Rperd   = w0*(Ls_val + Lg_val)/Q
Gm_eff  = wT/(2*w0*Rs)

print(f"gm      = {gm_val*1e3:.1f} mS")
print(f"P       = {P*1e3:.2f} mW")
print(f"Ceq     = {Ceq*1e12:.2f} pF  (mínimo {Ceq_min*1e12:.2f} pF)")
print(f"wT,eff  = {wT:.3e} rad/s")
print(f"Ls      = {Ls_val*1e9:.2f} nH")
print(f"Lg      = {Lg_val*1e9:.2f} nH")
print(f"Rperdas = {Rperd:.1f} ohm")
print(f"Gm,eff  = {Gm_eff*1e3:.1f} mS")

# ---------- Verificação ----------
Zin = gm_val*Ls_val/Ct_val + Rperd \
      + 1j*(w0*(Ls_val + Lg_val) - 1/(w0*Ct_val) - 1/(w0*Cb_val))
print("Zin(w0) =", np.round(Zin, 3))

# ---------- Dimensionamento de M1 ----------
uCox = 400e-6        # A/V^2  -> confirmar no PDK
Cox  = 16e-3         # F/m^2 (16 fF/um^2) -> confirmar no PDK
Vth  = 0.4           # V -> confirmar no PDK
L1   = Lmin

W, Vov = sp.symbols('W Vov', positive=True)

# Vov a partir do gm/Id escolhido (gm/Id = 2/Vov)
Vov_val = 2*Id/gm_val

# Corrente de dreno (lei quadrática, saturação)
eq_Id = sp.Eq(Id, sp.Rational(1, 2)*uCox*(W/L1)*Vov**2)

W1_val = float(sp.solve(eq_Id, W)[0].subs(Vov, Vov_val))

# Capacidades
Cgs_val = (2/3)*W1_val*L1*Cox
Cex_val = Ct_val - Cgs_val
Vgs_val = Vth + Vov_val               # ponto de partida para o Vbias

print(f"Vov = {Vov_val:.3f} V")
print(f"W1  = {W1_val*1e6:.1f} um   (M2 = M1, M0 = W1/5 = {W1_val/5*1e6:.1f} um)")
print(f"Cgs = {Cgs_val*1e15:.1f} fF")
print(f"Cex = {Cex_val*1e12:.2f} pF")
print(f"Vgs ≈ {Vgs_val:.2f} V")

# ---------- Polarização (espelho 1:N) ----------
N        = 5
W0_val   = W1_val/N
Iref_val = Id/N
Rb_val   = 10e3                       # Rb >> Rs (não carrega a entrada)
P_tot    = Vdd*(Id + Iref_val)

# ---------- Tanque de saída ----------
Rp_val = 400                          # Rp >> Zin do mixer (Ron ~ 25 ohm)
Ld_val = Rp_val/(Q*w0)                # Rp = Q*w0*Ld
Ctot   = 1/(w0**2*Ld_val)             # capacidade total no nó de saída

# Condensador de acoplamento: |Xc| <= 5 ohm
Xc_max = 5
Cc_min = 1/(w0*Xc_max)
Cc_val = 40e-12

# Parasitas no nó de saída (estimativas, a confirmar)
Cdd_M2  = Cgs_val                     # ordem de grandeza da cap. de dreno de M2
C_sw    = 40e-15                      # switches do mixer (a confirmar)
C_par   = Cp + Cdd_M2 + 0.04*Cc_val + C_sw
Cd_val  = Ctot - C_par

# Fração da corrente que vai para o mixer
Ron      = 25
frac_mix = Rp_val/(Rp_val + Ron + (2/np.pi**2)*10)

# ---------- Perdas das bobinas (modelo série R = w0*L/Q) ----------
R_Lg = w0*Lg_val/Q
R_Ls = w0*Ls_val/Q
R_Ld = w0*Ld_val/Q

# ---------- Ruído (estimativa) ----------
gamma = 1                             # 65 nm, canal curto (aprox.)
r     = (w0/wT)**2
F_M1   = gamma*gm_val*Rs*r
F_load = 4*Rs/Rp_val*r
F_ind  = (R_Lg + R_Ls)/Rs
F_Rb   = Rs/Rb_val
F      = 1 + F_M1 + F_load + F_ind + F_Rb
NF     = 10*np.log10(F)

print(f"\nLd      = {Ld_val*1e9:.2f} nH  (Rp = {Rp_val} ohm)")
print(f"Ctot    = {Ctot*1e12:.2f} pF")
print(f"Cpar    = {C_par*1e12:.2f} pF")
print(f"Cd      = {Cd_val*1e12:.2f} pF")
print(f"Cc      = {Cc_val*1e12:.0f} pF  (mínimo {Cc_min*1e12:.1f} pF)")
print(f"Corrente para o mixer = {frac_mix*100:.0f} %")
print(f"NF: M1 {F_M1:.3f} | carga {F_load:.3f} | bobinas {F_ind:.3f} | Rb {F_Rb:.3f}")
print(f"F = {F:.3f}  ->  NF = {NF:.2f} dB")

# =====================================================================
#                    VALORES PARA O CADENCE
# =====================================================================
print("\n" + "="*55)
print("               VALORES PARA O CADENCE")
print("="*55)
print("Fonte e entrada")
print(f"  Rs (porta 1)   = {Rs} ohm")
print(f"  Cb             = {Cb_val*1e12:.0f} pF")
print("Polarização")
print(f"  Vbias (início) ≈ {Vgs_val:.2f} V  -> varrer até Id = {Id*1e3:.0f} mA")
print(f"  Rb             = {Rb_val/1e3:.0f} kohm")
print(f"  M0 (díodo)     W = {W0_val*1e6:.2f} um, L = {L1*1e9:.0f} nm")
print(f"  Iref           = {Iref_val*1e3:.1f} mA")
print("Transístores")
print(f"  M1             W = {W1_val*1e6:.2f} um, L = {L1*1e9:.0f} nm")
print(f"  M2 (cascode)   W = {W1_val*1e6:.2f} um, L = {L1*1e9:.0f} nm, gate = Vdd")
print(f"  Cex (G-S M1)   = {Cex_val*1e12:.2f} pF")
print("Bobinas (L + R série + Cp)")
print(f"  Lg = {Lg_val*1e9:.2f} nH   R = {R_Lg:.2f} ohm   Cp = {Cp*1e15:.0f} fF")
print(f"  Ls = {Ls_val*1e9:.2f} nH   R = {R_Ls:.2f} ohm   Cp = {Cp*1e15:.0f} fF")
print(f"  Ld = {Ld_val*1e9:.2f} nH  R = {R_Ld:.2f} ohm   Cp = {Cp*1e15:.0f} fF")
print("Saída")
print(f"  Cd             = {Cd_val*1e12:.2f} pF  (afinar para ressoar em {freq/1e6:.0f} MHz)")
print(f"  Cc             = {Cc_val*1e12:.0f} pF")
print("Alimentação")
print(f"  Vdd            = {Vdd} V")
print("Objetivos a verificar")
print(f"  Id = {Id*1e3:.0f} mA | P = {P_tot*1e3:.2f} mW | S11 < -15 dB @ {freq/1e6:.0f} MHz")
print(f"  NF ≈ {NF:.2f} dB (2-4 dB) | Gm,eff ≈ {Gm_eff*1e3:.1f} mS | IIP3 >= -14 dBm")
print("="*55)