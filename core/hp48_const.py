"""Biblioteca de constantes fisicas HP-48GX CONLIB (capa core)."""

from dataclasses import dataclass
from typing import List, Optional, Union

from core.hp48_units import HP48UnitValue


@dataclass(frozen=True)
class HP48Constant:
    symbol: str
    ascii_alias: str
    name: str
    value_si: float
    unit_si: str
    value_eng: float
    unit_eng: str


CONSTANTS: List[HP48Constant] = [
    HP48Constant("NA", "NA", "Numero de Avogadro", 6.0221367e23, "1/mol", 6.0221367e23, "1/mol"),
    HP48Constant("k", "k", "Constante de Boltzmann", 1.380658e-23, "J/K", 7.26992e-27, "Btu/R"),
    HP48Constant("Vm", "Vm", "Volumen molar de gas ideal (STP)", 0.0224141, "m^3/mol", 359.039, "ft^3/lbmol"),
    HP48Constant("R", "R", "Constante universal de los gases", 8.31451, "J/(mol*K)", 1.98588, "Btu/(lbmol*R)"),
    HP48Constant("StdT", "StdT", "Temperatura estandar", 273.15, "K", 491.67, "R"),
    HP48Constant("StdP", "StdP", "Presion estandar (1 atm)", 101325.0, "Pa", 14.6959487755, "psi"),
    HP48Constant("\u03c3", "sigma", "Constante de Stefan-Boltzmann", 5.67051e-8, "W/(m^2*K^4)", 1.71229e-9, "Btu/(h*ft^2*R^4)"),
    HP48Constant("c", "c", "Velocidad de la luz en el vacio", 2.99792458e8, "m/s", 9.8357105643e8, "ft/s"),
    HP48Constant("\u03b50", "eps0", "Permitividad del vacio", 8.854187817e-12, "F/m", 8.854187817e-12, "F/m"),
    HP48Constant("\u03bc0", "mu0", "Permeabilidad del vacio", 1.2566370614e-6, "N/A^2", 1.2566370614e-6, "N/A^2"),
    HP48Constant("g", "g", "Aceleracion de la gravedad estandar", 9.80665, "m/s^2", 32.1740485564, "ft/s^2"),
    HP48Constant("G", "G", "Constante de gravitacion universal", 6.67259e-11, "m^3/(kg*s^2)", 1.06885e-9, "ft^3/(lbm*s^2)"),
    HP48Constant("h", "h", "Constante de Planck", 6.6260755e-34, "J*s", 6.28031e-37, "Btu*s"),
    HP48Constant("\u210f", "hbar", "Constante reducida de Planck (h/2pi)", 1.05457266e-34, "J*s", 9.99542e-38, "Btu*s"),
    HP48Constant("q", "q", "Carga elemental del electron", 1.60217733e-19, "C", 1.60217733e-19, "C"),
    HP48Constant("me", "me", "Masa del electron", 9.1093897e-31, "kg", 2.008277e-30, "lbm"),
    HP48Constant("mp", "mp", "Masa del proton", 1.6726231e-27, "kg", 3.687503e-27, "lbm"),
    HP48Constant("mn", "mn", "Masa del neutron", 1.6749286e-27, "kg", 3.692586e-27, "lbm"),
    HP48Constant("m\u03bc", "mmu", "Masa del muon", 1.8835327e-28, "kg", 4.152479e-28, "lbm"),
    HP48Constant("u", "u", "Unidad de masa atomica unificada", 1.6605402e-27, "kg", 3.660865e-27, "lbm"),
    HP48Constant("q/me", "q/me", "Relacion carga/masa del electron", 1.75881962e11, "C/kg", 7.97787e10, "C/lbm"),
    HP48Constant("\u03b1", "alpha", "Constante de estructura fina", 7.29735308e-3, "", 7.29735308e-3, ""),
    HP48Constant("\u03a60", "Phi0", "Cuanto de flujo magnetico", 2.06783461e-15, "Wb", 2.06783461e-15, "Wb"),
    HP48Constant("F", "F", "Constante de Faraday", 96485.309, "C/mol", 96485.309, "C/mol"),
    HP48Constant("R\u221e", "Rinf", "Constante de Rydberg", 1.0973731534e7, "1/m", 3.34479337e6, "1/ft"),
    HP48Constant("a0", "a0", "Radio de Bohr", 5.29177249e-11, "m", 1.73614583e-10, "ft"),
    HP48Constant("\u03bcB", "muB", "Magneton de Bohr", 9.2740154e-24, "J/T", 8.79007e-27, "Btu/T"),
    HP48Constant("\u03bcN", "muN", "Magneton nuclear", 5.0507866e-27, "J/T", 4.78722e-30, "Btu/T"),
    HP48Constant("\u03bb0", "lambda0", "Longitud de onda del foton de 1 eV", 1.23984244e-6, "m", 4.06772454e-6, "ft"),
    HP48Constant("\u03bbc", "lambdac", "Longitud de onda Compton del electron", 2.42631058e-12, "m", 7.96033655e-12, "ft"),
    HP48Constant("\u03bbcp", "lambdacp", "Longitud de onda Compton del proton", 1.32141002e-15, "m", 4.33533471e-15, "ft"),
    HP48Constant("\u03bbcn", "lambdacn", "Longitud de onda Compton del neutron", 1.3195911e-15, "m", 4.32936713e-15, "ft"),
    HP48Constant("c1", "c1", "Primera constante de radiacion", 3.7417749e-16, "W*m^2", 1.1870e8, "Btu*ft^2/h"),
    HP48Constant("c2", "c2", "Segunda constante de radiacion", 1.438769e-2, "m*K", 8.4966e-2, "ft*R"),
    HP48Constant("c3", "c3", "Constante de desplazamiento de Wien", 2.897756e-3, "m*K", 1.7112e-2, "ft*R"),
    HP48Constant("f0", "f0", "Frecuencia del foton de 1 eV", 2.41798836e14, "Hz", 2.41798836e14, "Hz"),
    HP48Constant("kJ", "kJ", "Constante de Josephson", 4.8359767e14, "Hz/V", 4.8359767e14, "Hz/V"),
    HP48Constant("RK", "RK", "Constante de von Klitzing", 25812.8056, "Ohm", 25812.8056, "Ohm"),
    HP48Constant("re", "re", "Radio clasico del electron", 2.81794092e-15, "m", 9.24521299e-15, "ft"),
    HP48Constant("I0", "I0", "Intensidad sonora de referencia", 1e-12, "W/m^2", 3.1700e-13, "Btu/(h*ft^2)"),
]


def list_constants() -> List[HP48Constant]:
    return list(CONSTANTS)


def search_constants(query: str = "") -> List[HP48Constant]:
    q = (query or "").strip().lower()
    if not q:
        return list(CONSTANTS)
    return [
        c for c in CONSTANTS
        if q in c.symbol.lower() or q in c.ascii_alias.lower() or q in c.name.lower()
    ]


def find_constant(symbol_or_alias: str) -> Optional[HP48Constant]:
    key = (symbol_or_alias or "").strip()
    if not key:
        return None
    for c in CONSTANTS:
        if key == c.symbol or key == c.ascii_alias:
            return c
    kl = key.lower()
    for c in CONSTANTS:
        if kl == c.symbol.lower() or kl == c.ascii_alias.lower():
            return c
    return None


def get_constant(
    symbol_or_alias: str,
    system: str = "SI",
    with_units: bool = True,
) -> Union[HP48UnitValue, float]:
    c = find_constant(symbol_or_alias)
    if c is None:
        raise KeyError(f"Constante desconocida: {symbol_or_alias}")
    sys_u = (system or "SI").strip().upper()
    if sys_u == "ENG":
        val, unit = c.value_eng, c.unit_eng
    else:
        val, unit = c.value_si, c.unit_si
    if with_units and unit:
        return HP48UnitValue(float(val), unit)
    return float(val)
