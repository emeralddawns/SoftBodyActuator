from flask import Flask, jsonify, render_template, redirect, request, url_for
from class_bellows import *
from fcn_metric import metric_system
from gen_report import generate_report_endpoint
import json
import copy
import os

app = Flask(__name__)


# Get form information
@app.route("/", methods=['GET'])
def index():
    return render_template("index.html")


# Update form on same page
@app.route("/simulate", methods=['POST'])
def simulate():
    """AJAX backend for running simulation"""
    try:
        rnd_to = 4
        data = request.get_json()

        material = data.get("materialType")
        model = data.get("modelType")
        length_units = data.get("lengthUnits")
        pressure_units = data.get("pressureUnits")

        max_p = metric_system(float(data.get("max_p")), pressure_units, "base")
        r_c = metric_system(float(data.get("channelRad")), length_units, "base")
        septum_t = metric_system(float(data.get("septumThickness")), length_units, "base")
        max_angle = float(data.get("maxAngle"))
        min_adj_angle = float(data.get("minAdjAngle"))

        mode = data.get("kinematicsMode")

        if mode == "forward":
            pressure_A = metric_system(float(data.get("chanA_p")), pressure_units, "base")
            pressure_B = metric_system(float(data.get("chanB_p")), pressure_units, "base")
        elif mode == "inverse":
            x_pos = metric_system(float(data.get("target_x")), length_units, "base")
            z_pos = metric_system(float(data.get("target_z")), length_units, "base")
            priority = data.get("ikPriority")

        bellow_buddy = Bellows("user_current")

        # Handle custom material
        if material == "Custom":
            custom_mat = data.get("customMaterial")
            if custom_mat:
                # **Temporarily** add custom material to custom_mats.json **in memory**
                bellow_buddy.mat_constants = custom_mat
                bellow_buddy.material_type = custom_mat.get('name', 'Custom Material')
            else:
                return jsonify({
                    'success': False,
                    'error': 'Custom material data is required'
                }), 400
        else:
            bellow_buddy.material_selection(material)

        bellow_buddy.material_selection(material)
        bellow_buddy.model_selection(model)
        bellow_buddy.channel_rad = r_c
        bellow_buddy.septum_t = septum_t
        bellow_buddy.max_bell_angle = max_angle
        bellow_buddy.min_adj_angle = min_adj_angle

        segments = data.get("segments", [])
        for seg in segments:
            length_m = metric_system(seg['length'], length_units, "base")
            radius_m = metric_system(seg['outer_radius'], length_units, "base")
            thickness_m = metric_system(seg['wall_thickness'], length_units, "base")
            bellow_buddy.add_segment(length_m, radius_m, thickness_m)

        bellow_buddy.segment_calculations_pre()
        if mode == "forward":
            bellow_buddy.pressure_to_moment(pressure_A, pressure_B)
            bellow_buddy.segment_calculations_post()
            delta_p_base = pressure_A - pressure_B
            delta_p = round(metric_system(delta_p_base, "base", pressure_units), rnd_to)
        elif mode == "inverse":
            closest, delta_p_base = bellow_buddy.inverse_kinematics([x_pos, 0, z_pos], priority)

            bellow_buddy.pressure_to_moment(delta_p_base, 0)
            bellow_buddy.segment_calculations_post()
            delta_p = round(metric_system(delta_p_base, "base", pressure_units), rnd_to)

        # bellows_plot = bellow_buddy.plot_bellows(length_units=length_units)
        p_ee = bellow_buddy.p_ee.tolist() if hasattr(bellow_buddy.p_ee, 'tolist') else bellow_buddy.p_ee

        p_ee_display = [
            metric_system(p_ee[0], "base", length_units),
            metric_system(p_ee[1], "base", length_units),
            metric_system(p_ee[2], "base", length_units),
        ]

        # % Uncertainty
        per_calc = 1
        from_steps = 5 ** 0.5
        uncertainty_display = {
            'x_std': p_ee_display[0] * (per_calc * from_steps) / 100,
            'z_std': p_ee_display[2] * (per_calc * from_steps) / 100
        }

        segments_display = bellow_buddy.get_segments_display(length_units)
        segments_df = segments_display.to_dict('records')

        # Convert final_transform numpy array to list for JSON serialization
        final_transform = bellow_buddy.final_transform
        if hasattr(final_transform, 'tolist'):
            final_transform = final_transform.tolist()
        else:
            # If it's already a list or needs conversion
            final_transform = [[float(val) for val in row] for row in final_transform]

        bellow_sweep = copy.deepcopy(bellow_buddy)
        sweep_plots = bellow_sweep.sweep_pressure_and_plot(
            p_min=-max_p,
            p_max=max_p,
            length_units=length_units,
            pressure_units=pressure_units,
            max_angle=max_angle,
        )

        bellow_buddy.sweep_max_x = bellow_sweep.sweep_max_x
        bellow_buddy.sweep_max_z = bellow_sweep.sweep_max_z
        bellow_buddy.sweep_min_z = bellow_sweep.sweep_min_z

        bellows_plot = bellow_buddy.plot_bellows_movement(delta_p_base, length_units=length_units, pressure_units=pressure_units)
        bellows_plot_report = bellow_buddy.plot_bellows(length_units=length_units)

        validations = bellow_buddy.validate_design()

        return jsonify({
            'success': True,
            'material': material,
            'model': model,
            'length_units': length_units,
            'pressure_units': pressure_units,
            'end_effector': p_ee_display,
            'uncertainty': uncertainty_display,
            'segments': segments_df,
            'delta_p': delta_p,
            'validations': validations,
            'final_transform': final_transform,
            'pressure_unit_label': get_pressure_label(pressure_units),
            'length_unit_label': get_length_label(length_units),
            'bellows_plot_report': json.loads(bellows_plot_report.to_json()),  # Convert to JSON
            'bellows_plot': bellows_plot.to_plotly_json(),
            # 'bellows_plot': movement_plot.to_plotly_json(),
            'sweep_plots': {
                'tip_vs_pressure': sweep_plots['tip_vs_pressure'].to_plotly_json(),
                'workspace': sweep_plots['workspace'].to_plotly_json()
            }

        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


@app.route("/save_material", methods=['POST'])
def save_material():
    """Save a custom material to custom_mats.json"""
    try:
        data = request.get_json()
        material_name = data.get('name')

        if not material_name:
            return jsonify({
                'success': False,
                'error': 'Material name is required'
            }), 400

        # Read existing materials
        materials_path = 'Resources/custom_mats.json'

        if os.path.exists(materials_path):
            with open(materials_path, 'r') as f:
                materials = json.load(f)
        else:
            materials = {}

        # Check if material already exists
        if material_name in materials:
            return jsonify({
                'success': False,
                'error': f'Material "{material_name}" already exists. Please use a different name.'
            }), 400

        # Create material entry (without the 'name' key)
        material_data = {
            "Ax-Pre-Strain": data.get("Ax-Pre-Strain"),
            "K": data.get("K"),
            "v": data.get("v"),
            "mooney-rivlin": data.get("mooney-rivlin"),
            "neo-hookean": data.get("neo-hookean"),
            "ogden": data.get("ogden")
        }

        # Add to materials dictionary
        materials[material_name] = material_data

        # Write back to file with proper formatting
        with open(materials_path, 'w') as f:
            json.dump(materials, f, indent=2)

        return jsonify({
            'success': True,
            'message': f'Material "{material_name}" saved successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route("/get_materials", methods=['GET'])
def get_materials():
    """Get **all** available materials"""
    try:
        materials_path = 'Resources/custom_mats.json'

        if os.path.exists(materials_path):
            with open(materials_path, 'r') as f:
                materials = json.load(f)
            return jsonify(materials)
        else:
            return jsonify({})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route("/delete_material/<material_name>", methods=['DELETE'])
def delete_material(material_name):
    """Delete a custom material
    - Not currently implemented out of fear of deleting something important
     right before the presentation"""
    try:
        materials_path = 'Resources/custom_mats.json'

        # List of protected materials that cannot be deleted
        protected_materials = ['Dragon Skin 30', 'EcoFlex 0050', 'Sylgard 184']

        if material_name in protected_materials:
            return jsonify({
                'success': False,
                'error': 'Cannot delete built-in materials'
            }), 400

        if os.path.exists(materials_path):
            with open(materials_path, 'r') as f:
                materials = json.load(f)

            if material_name in materials:
                del materials[material_name]

                with open(materials_path, 'w') as f:
                    json.dump(materials, f, indent=2)

                return jsonify({
                    'success': True,
                    'message': f'Material "{material_name}" deleted successfully'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'Material not found'
                }), 404
        else:
            return jsonify({
                'success': False,
                'error': 'Materials file not found'
            }), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/generate_report', methods=['POST'])
def generate_report():
    return generate_report_endpoint()


if __name__ == '__main__':
    app.run(debug=True)
