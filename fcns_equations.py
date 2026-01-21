import math
import numpy as np


def init_shear_modulus(type_, coeffs_dict):
    """
    'tis μ (mu)
    :param type_:
    :param coeffs_dict:
    :return:
    """
    if type_ == "mooney-rivlin":
        C_10 = coeffs_dict[type_]["C_10"]
        C_01 = coeffs_dict[type_]["C_01"]
        return 2 * (C_10 + C_01)
    elif type_ == "neo-hookean":
        return coeffs_dict[type_]['neo_shear_modulus']
    elif type_ == "ogden":
        return (coeffs_dict[type_]['mu1']*coeffs_dict[type_]['alpha1']) / 2

def tangent_modulus(type_, coeffs_dict):
    """
    'tis E
    :param type_:
    :param coeffs_dict:
    :return:
    """

    lam = 1 + coeffs_dict['Ax-Pre-Strain']
    if type_ == "mooney-rivlin":
        C_10 = coeffs_dict[type_]["C_10"]
        C_01 = coeffs_dict[type_]["C_01"]

        term1 = (-C_01 * lam ** (-2)) * (lam ** 2 - lam ** (-1))
        term2 = (C_10 + C_01 * lam ** (-1)) * (2 * lam + lam ** (-2))
        return 2 * (term1 + term2)
    elif type_ == "neo-hookean":
        term1 = coeffs_dict[type_]["neo_shear_modulus"]
        term2 = 2 * (1 + coeffs_dict["Ax-Pre-Strain"])
        term3 = (1 + coeffs_dict["Ax-Pre-Strain"]) ** -2
        return term1 * (term2 + term3)
    elif type_ == "ogden":
        term1 = coeffs_dict[type_]['alpha1'] * (lam ** (coeffs_dict[type_]['alpha1'] - 1))
        term2 = coeffs_dict[type_]['alpha1'] / 2
        term3 = lam ** (-(coeffs_dict[type_]['alpha1']/2)-1)
        return coeffs_dict[type_]['mu1'] * (term1 + (term2 * term3))


def moment_area_2nd(outer_rad, inner_rad):
    term1 = math.pi / 4
    term2 = (outer_rad ** 4) - (inner_rad ** 4)
    return term1 * term2


def flexural_rigidity(tan_mod_E, stiffness_I):
    return tan_mod_E * stiffness_I


def transformation_matrix(theta, curvature):

    eps = 1e-8
    zero_k_mask = np.abs(curvature) < eps

    # DO NOT CHANGE MY PANDAS
    k = curvature.copy(deep=True)
    k[zero_k_mask] = eps

    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)

    tf = np.zeros((len(theta), 4, 4))

    # Row 0
    tf[:, 0, 0] = cos_theta
    tf[:, 0, 2] = sin_theta
    tf[:, 0, 3] = (1 - cos_theta) / k

    # Row 1
    tf[:, 1, 1] = 1

    # Row 2
    tf[:, 2, 0] = -sin_theta
    tf[:, 2, 2] = cos_theta
    tf[:, 2, 3] = sin_theta / k

    # Row 3
    tf[:, 3, 3] = 1

    return tf


def chain_multiply(tf):
    result = tf[0]
    end_pos = [result[0:3, 3]]
    for i in range(1, tf.shape[0]):
        result = result @ tf[i]
        end_pos.append(result[0:3, 3])
    return end_pos, result
