"""Integer coordinates of the native interval and the homogeneous root bands."""
from math import isqrt


def bands(n,k,a,b,length,disp,v):
    if a<=0 or length<=0 or v<=0:
        raise ValueError("positive leading coefficient, length and denominator required")
    if v==1:
        return [(-disp,length)]
    w=max(1,length//(2*v))
    h=isqrt(k*n)
    minus=v*(-h-b)//a-w//2
    plus=v*(h-b)//a-w//2
    if plus<=minus+w:
        return [(minus,plus-minus+w)]
    return [(minus,w),(plus,w)]
