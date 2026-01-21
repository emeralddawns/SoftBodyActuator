import pandas as pd
from fcns_equations import *
from fcn_metric import metric_system
import json
import plotly.graph_objects as go


class Bellows:
    def __init__(self, bellows_name):
        self.name = bellows_name

        # Channel Geometry - METERS
        self.channel_rad = 5.0e-3
        self.septum_t = 8.0e-4

        # Actuation Pressure (uniform across all segments) - PASCALS
        self.chanA_p = 60_000
        self.chanB_p = 20_000

        self.min_adj_angle = 0
        self.max_bell_angle = 360

        # Manufacturing Pre-Strain
        self.materials_file = 'Resources/custom_mats.json'
        self.pre_stretch_ratio = 1.15

        # Hooray! I'm allowed to use Pandas again
        self.segments = pd.DataFrame()

        self.validations = {"Incompressibility": "Not Checked",
                            "Thin Wall Assumption": "Not Checked"}
        self.sweep_max_x = None
        self.sweep_max_z = None
        self.sweep_min_z = None

    def add_segment(self, length, outer_radius, wall_thickness):
        # Add new segment to dataframe
        new_segment = pd.DataFrame({'length': [length],
                                    'radius_out': [outer_radius],
                                    'wall_thickness': [wall_thickness]})
        # add L, Outer Radius, Wall Thickness to new 'Segment {i}' row
        self.segments = pd.concat([self.segments, new_segment], ignore_index=True)

    def material_selection(self, mat_type):
        self.material_type = mat_type
        with open('Resources/custom_mats.json') as f:
            full_file = json.load(f)
            self.mat_constants = full_file[mat_type]

    def model_selection(self, model_type):
        self.model_type = model_type
        self.init_shear_mod = init_shear_modulus(self.model_type, self.mat_constants)
        self.tan_mod = tangent_modulus(self.model_type, self.mat_constants)

    def validate_design(self):
        # Assumption of Perfect Incompressibility
        E_approx = 3 * self.init_shear_mod
        E_full = (9 * self.mat_constants['K'] * self.init_shear_mod) / (
                3 * self.mat_constants['K'] + self.init_shear_mod)
        perc_diff = round((abs(E_approx - E_full) / E_full) * 100, 4)

        self.validations = {"Incompressibility": "Not Checked",
                            "Thin Wall Assumption": "Not Checked"}
        if perc_diff >= 2.0:
            self.validations[
                "Incompressibility"] = f"Failed: >= 2% Difference between E_approx and E_full: {perc_diff}%."
        else:
            self.validations[
                "Incompressibility"] = f"Passed: < 2% Difference between E_approx and E_full: {perc_diff}%."

        # Thin wall assumption
        self.segments["thin wall"] = ((self.segments["wall_thickness"] / self.segments["radius_out"]) < 0.2)

        # Check which segments failed
        failed_segments = []
        for idx, passed in enumerate(self.segments["thin wall"]):
            if not passed:
                ratio = self.segments.loc[idx, "wall_thickness"] / self.segments.loc[idx, "radius_out"]

                # Rows idx starts at 0
                failed_segments.append(f"Segment {idx + 1} (t/r_i = {ratio:.3f})<br>")

        if failed_segments:
            self.validations["Thin Wall Assumption"] = f"Failed Segments:<br>• {'• '.join(failed_segments)}"
        else:
            self.validations["Thin Wall Assumption"] = "Passed: All segments satisfy t/r_i < 0.2"

        # Arc length conservation
        sum_rhotheta = (self.segments['rho'] * self.segments["arc_angle_rads"]).sum()
        error = abs(self.sum_prestrainL - sum_rhotheta) / self.sum_prestrainL

        if error < 0.001:
            self.validations["Arc Length Conservation"] = "Passed: Total Arc Length for all segments matches pre-strained length."
        else:
            self.validations["Arc Length Conservation"] = "Failed: Total Arc Length for all segments does not match pre-strained length."

        # Min Angle Check
        failed_min_angle = []
        for idx, passed in enumerate(self.segments["valid_angle"]):
            if not passed:
                failed_min_angle.append(f"Segment {idx + 1} ({round(self.segments.loc[idx, 'adj_angle'], 3)}° angle.)<br>")

        if failed_min_angle:
            self.validations["Min Angle Check"] = f"Failed Segments:<br>• {'• '.join(failed_min_angle)}"
        else:
            self.validations["Min Angle Check"] = f"Passed: All adjacent segments have > {self.min_adj_angle}° separation. "

        # Clipping Check
        failed_clipping = []
        # Check if motion tracking data is available
        if hasattr(self, 'motion_intersections'):
            # Use motion-based intersection tracking
            for idx in range(len(self.segments)):
                intersecting_segments = self.motion_intersections[idx]
                if intersecting_segments:
                    # Sort the intersecting segments for consistent reporting
                    intersecting_list = sorted(list(intersecting_segments))
                    partners_str = ", ".join([f"Segment {p}" for p in intersecting_list])
                    failed_clipping.append(
                        f"Segment {idx} intersected with {partners_str} during motion<br>"
                    )
        else:
            # Fallback to final position check only
            for idx, passed in enumerate(self.segments["clipping"]):
                if float(passed) != 0:
                    failed_clipping.append(
                        f"Segment {idx} intersects Segment {int(passed)} at final position<br>"
                    )

        # Add the validation result to the dictionary
        if failed_clipping:
            self.validations["Segment Self-Crossing"] = f"Failed Segments:<br>• {'• '.join(failed_clipping)}"
        else:
            self.validations["Segment Self-Crossing"] = "Passed: No segment clipping detected during motion."

        # Curvature Check
        questionable_curvature = []
        for idx, curvature in enumerate(self.segments["curvature"]):
            if curvature > 500:
                questionable_curvature.append(f"Segment {idx} has a curvature {curvature} > 500 rad/m <br>")

        if questionable_curvature:
            self.validations["Curvature"] = f"Failed Segments:<br>• {'• '.join(questionable_curvature)}"
        else:
            self.validations["Curvature"] = "Passed: No curvatures > 500 rad/m."

        return self.validations

    def rot_dir(self, a, b, c):
        """
        Return True if the sequence of points (a → b → c) makes a
        counter-clockwise turn.

        Checking the sign of the 2D cross product:
            (c.x - a.x)*(b.y - a.y) - (c.y - a.y)*(b.x - a.x)

        Positive = CCW orientation.
        """

        return "ccw" if (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0]) else "cw"

    def segments_intersect(self, p1, p2, p3, p4):
        def ccw(a, b, c):
            """
            Return True if the sequence of points (a → b → c) makes a
            counter-clockwise turn.

            Checking the sign of the 2D cross product:
                (c.x - a.x)*(b.y - a.y) - (c.y - a.y)*(b.x - a.x)

            Positive = CCW orientation.
            """
            return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0])

        # Condition 1: p3 and p4 are on opposite sides of p1→p2
        cond1 = ccw(p1, p3, p4) != ccw(p2, p3, p4)

        # Condition 2: p1 and p2 are on opposite sides of p3→p4
        cond2 = ccw(p1, p2, p3) != ccw(p1, p2, p4)

        # Both conditions must be true for a proper intersection
        return cond1 and cond2

    def segment_calculations_pre(self):
        # 2nd Moment Area
        self.segments['radius_in'] = self.segments['radius_out'] - self.segments['wall_thickness']

        self.segments['I'] = moment_area_2nd(self.segments['radius_out'], self.segments['radius_in'])
        # Flexural Rigidity
        self.segments['EI'] = self.tan_mod * self.segments['I']

        self.segments['length_pre'] = self.segments['length'] * (1 + self.mat_constants["Ax-Pre-Strain"])

        # x hasn't moved yet, 2D, z is the length of the pre-strained segments
        self.default_ee = [0.0, 0.0, self.segments['length_pre'].sum()]

    def pressure_to_moment(self, p_a, p_b):

        delta_p = p_a - p_b

        # channel area
        A_c = (math.pi * self.channel_rad ** 2) / 2

        # centroid distance from neutral axis
        y_c = (self.septum_t / 2) + ((4 * self.channel_rad) / (3 * math.pi))  # + self.channel_rad
        # Moment generated by two symmetric channels under differential pressure
        self.M = delta_p * A_c * y_c

    def segment_calculations_post(self):
        # Curvature, kappa
        self.segments['curvature'] = self.M / self.segments['EI']
        self.segments['rho'] = 1 / self.segments['curvature']

        self.segments["arc_angle_rads"] = self.segments['curvature'] * self.segments['length_pre']
        self.segments["arc_angle_deg"] = self.segments["arc_angle_rads"] * (180 / math.pi)

        # Linear Algebra ftw
        self.transform_mats = transformation_matrix(self.segments["arc_angle_rads"], self.segments['curvature'])

        # Final Transformation Matrix
        self.segments["end_position"], self.final_transform = chain_multiply(self.transform_mats)

        self.segments[["x", "y", "z"]] = pd.DataFrame(self.segments["end_position"].tolist(), index=self.segments.index)
        self.segments.drop(columns=["end_position"], inplace=True)

        self.p_ee = self.final_transform[0:3, 3]

        # Total Strain for each segment
        self.segments["bending_strain"] = self.segments["curvature"] * self.segments["radius_out"]
        self.segments["total_strain"] = self.segments["bending_strain"] + self.mat_constants["Ax-Pre-Strain"]

        # Needed later in plotting and checks
        self.sum_prestrainL = self.segments['length_pre'].sum()

        # Needed for Design Check (and pressure sweep plots)
        self.segments["total_angle_deg"] = self.segments["arc_angle_deg"].cumsum()
        self.segments["adj_angle"] = 0.0
        self.segments["valid_angle"] = True

        for i in self.segments.index:
            if i == 0:
                # First segment: previous segment is from (1, 0) to (0, 0)

                pt1 = (1, 0)
                pt2 = (0, 0)

            elif i == 1:
                # Second segment: previous segment starts at base
                pt1 = (0, 0)
                pt2 = (self.segments.loc[i - 1, "x"], self.segments.loc[i - 1, "z"])
            else:
                pt1 = (self.segments.loc[i - 2, "x"], self.segments.loc[i - 2, "z"])
                pt2 = (self.segments.loc[i - 1, "x"], self.segments.loc[i - 1, "z"])

            pt3 = (self.segments.loc[i, "x"], self.segments.loc[i, "z"])

            self.segments.loc[i, "adj_angle"] = self.angle_between_three_points(pt1, pt2, pt3, deg=True)
            direction = self.rot_dir(pt1, pt2, pt3)
            if direction == "ccw":
                self.segments.loc[i, "adj_angle"] = -self.segments.loc[i, "adj_angle"]

        if not self.chanA_p == self.chanB_p:
            direction = "cw" if self.chanA_p > self.chanB_p else "ccw"
            for idx in self.segments.index:
                angle = self.segments.loc[idx, "adj_angle"]
                if direction == "cw":
                    # if angle is negative (going in the wrong direction), or too small
                    if (angle <= 0) or (angle < self.min_adj_angle):
                        self.segments.loc[idx, "valid_angle"] = False
                else:
                    # if angle is positive (going in the wrong direction), or too "small"
                    if (angle >= 0) or (angle > -self.min_adj_angle):
                        self.segments.loc[idx, "valid_angle"] = False

        # Geometry Check
        self.segments['clipping'] = 0
        points = [(0.0, 0.0)] + list(zip(self.segments["x"], self.segments["z"]))
        n = len(points) - 1

        for i in range(n):
            # Start and end of first segment
            p1, p2 = points[i], points[i + 1]
            # skip adjacent segments
            for j in range(i + 2, n):
                # Start and end of second segment
                p3, p4 = points[j], points[j + 1]

                if self.segments_intersect(p1, p2, p3, p4):
                    self.segments.loc[i, 'clipping'] = j
                    self.segments.loc[j, 'clipping'] = i
                    # self.segments.loc[i + 1, 'clipping'] = j + 1
                    # self.segments.loc[j + 1, 'clipping'] = i + 1

    def euclidean_dist(self, pt1, pt2):
        return math.hypot(pt1[0] - pt2[0], pt1[1] - pt2[1])

    def angle_between_three_points(self, pt1, pt2, pt3, deg=True):
        """
        Calculate the angle formed by points pt1-pt2-pt3.

        """

        a = self.euclidean_dist(pt1, pt2)
        b = self.euclidean_dist(pt2, pt3)
        c = self.euclidean_dist(pt3, pt1)

        # Law of Cosines
        numerator = c ** 2 - (a ** 2 + b ** 2)
        denominator = -2 * a * b
        radians = math.acos(numerator / denominator)
        if deg:
            return round(radians * (180 / math.pi), 7)
        else:
            return round(radians, 7)

    def sweep_pressure_and_plot(self, p_min=-50000, p_max=50000, n=1000, length_units='base',
                       pressure_units='base', max_angle=360):
        # Create pressure sweep
        delta_ps = np.linspace(p_min, p_max, n)

        # Storage
        xs = []
        ys = []
        zs = []
        dps = []

        for dp in delta_ps:
            if dp == 0.0:
                continue
            # Compute M based on new delta_p
            p_a = dp
            p_b = 0
            self.pressure_to_moment(p_a, p_b)

            # Run full geometry + FK
            self.segment_calculations_post()

            # Starts at negative and goes to positive
            if abs(self.segments["total_angle_deg"].min()) > max_angle:
                # Don't register values yet, they don't make sense
                continue
            elif abs(self.segments["total_angle_deg"].max()) > max_angle:
                # No more calcs needed, angles have gone too extreme
                break
            else:
                # Extract tip position and note pressure
                xs.append(self.p_ee[0])
                ys.append(self.p_ee[1])
                zs.append(self.p_ee[2])
                dps.append(dp)

        # Convert to arrays
        xs = np.array(xs)
        ys = np.array(ys)
        zs = np.array(zs)
        dps = np.array(dps)

        # Convert to display units
        xs_display = metric_system(xs, 'base', length_units)
        ys_display = metric_system(ys, 'base', length_units)
        zs_display = metric_system(zs, 'base', length_units)
        delta_ps_display = metric_system(dps, 'base', pressure_units)

        self.sweep_max_x = math.ceil(max(abs(xs_display.min()), abs(xs_display.max())) / 10) * 10 + 10
        self.sweep_max_z = math.ceil(abs(zs_display.max()) / 10) * 10 + 10
        self.sweep_min_z = -math.ceil(abs(zs_display.min()) / 10) * 10 - 10

        # Convert to lists
        xs_display = xs_display.tolist() if hasattr(xs_display, 'tolist') else list(xs_display)
        ys_display = ys_display.tolist() if hasattr(ys_display, 'tolist') else list(ys_display)
        zs_display = zs_display.tolist() if hasattr(zs_display, 'tolist') else list(zs_display)
        delta_ps_display = delta_ps_display.tolist() if hasattr(delta_ps_display, 'tolist') else list(delta_ps_display)

        # --- Plot 1: Tip Position vs Differential Pressure --- #
        # plt.figure(figsize=(8, 5))
        # plt.plot(dps, xs, label='x coordinate')
        # plt.plot(dps, ys, label='y coordinate')
        # plt.plot(dps, zs, label='z coordinate')
        # plt.xlabel("Δp (Pa)")
        # plt.ylabel("Position (m)")
        # plt.title("Tip Position vs Differential Pressure")
        # plt.legend()
        # plt.grid(True)
        # plt.show()

        length_label = get_length_label(length_units)
        pressure_label = get_pressure_label(pressure_units)

        fig1 = go.Figure()

        fig1.add_trace(go.Scatter(
            x=delta_ps_display, y=xs_display,
            mode='lines',
            name='x coordinate',
            line=dict(width=2),
        ))

        fig1.add_trace(go.Scatter(
            x=delta_ps_display, y=ys_display,
            mode='lines',
            name='y coordinate',
            line=dict(width=2)
        ))

        fig1.add_trace(go.Scatter(
            x=delta_ps_display, y=zs_display,
            mode='lines',
            name='z coordinate',
            line=dict(width=2)
        ))

        fig1.update_layout(
            title={
                'text': 'Tip Position vs Differential Pressure',
                'font': {'size': 18, 'color': '#00ff9d', 'family': 'JetBrains Mono'}
            },
            xaxis_title=f'Δp ({pressure_label})',
            yaxis_title=f'Position ({length_label})',
            hovermode='x unified',
            xaxis=dict(
                title=f'Δp ({pressure_label})',
                hoverformat='.3f'
            ),
            template='plotly_dark',
            paper_bgcolor='#141b24',
            plot_bgcolor='#0a0e12',
            font=dict(color='#e8f0ff', family='IBM Plex Sans'),
            legend=dict(
                bgcolor='rgba(20, 27, 36, 0.8)',
                bordercolor='#2a3f5f',
                borderwidth=1
            ),
            autosize=True,
            margin=dict(l=50, r=50, t=50, b=50, pad=10),
        )

        # fig1 = fig1.to_html(full_html=False, include_plotlyjs='cdn')

        # --- Plot 2: Working Space --- #
        # plt.figure(figsize=(8, 5))
        # plt.scatter(xs, zs, c=dps, cmap='viridis')
        # plt.scatter([self.default_ee[0]], [self.default_ee[2]],
        #             c='red', s=40, edgecolor='black', label='Default EE')
        # plt.xlabel("X-Coordinates")
        # plt.ylabel("Z-Coordinates")
        # plt.title("Reachable Positions for Bellows End Effector")
        # plt.grid(True)
        # plt.colorbar(label="Δp (Pa)")
        # plt.legend()
        # plt.show()

        fig2 = go.Figure()

        fig2.add_trace(go.Scatter(
            x=xs_display, y=zs_display,
            mode='markers',
            marker=dict(
                size=4,
                color=delta_ps_display,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title=dict(
                    text=f'Δp ({pressure_label})',
                    font=dict(size=12),
                    side='top'),
                    tickfont=dict(color='#e8f0ff', ),
                    orientation='h',  # Horizontal orientation
                    x=0.5,  # Center horizontally
                    xanchor='center',  # Anchor at center
                    y=-0.15,  # Position below the plot
                    yanchor='top',  # Anchor at top of colorbar
                    len=0.6,  # Length as fraction of plot width (60%)
                    thickness=15,  # Thickness in pixels
                    tickmode='auto'
                )
            ),
            text=[f'Δp: {dp:.3f} {pressure_label}<br>x: {x:.3f} {length_label}<br>z: {z:.3f} {length_label}'
                  for dp, x, z in zip(delta_ps_display, xs_display, zs_display)],
            hovertemplate='%{text}<extra></extra>',
            showlegend=False
        ))

        default_x_display = metric_system(self.default_ee[0], 'base', length_units)
        default_z_display = metric_system(self.default_ee[2], 'base', length_units)

        fig2.add_trace(go.Scatter(
            x=[default_x_display], y=[default_z_display],
            mode='markers',
            marker=dict(size=10, color='red', line=dict(color='black', width=2)),
            name='Default EE',
            text=f'Default Position<br>x: {default_x_display:.4f} {length_label}<br>z: {default_z_display:.4f} {length_label}',
            hoverinfo='text',
        ))

        fig2.update_layout(
            title={
                'text': 'Reachable Positions for Bellows End Effector',
                'font': {'size': 18, 'color': '#00ff9d', 'family': 'JetBrains Mono'}
            },
            xaxis_title=f'X-Coordinates ({length_label})',
            yaxis_title=f'Z-Coordinates ({length_label})',
            xaxis=dict(range=[-self.sweep_max_x, self.sweep_max_x]),
            yaxis=dict(
                range=[self.sweep_min_z, self.sweep_max_z],
                scaleanchor='x',  # same physical scale as x
                scaleratio=1
            ),
            hovermode='closest',
            template='plotly_dark',
            paper_bgcolor='#141b24',
            plot_bgcolor='#0a0e12',
            font=dict(color='#e8f0ff', family='IBM Plex Sans'),
            legend=dict(
                orientation='h',
                x=0.05,  # Center horizontally
                xanchor='center',
                y=-0.2,  # Position next to colorbar
                yanchor='top',
            ),
            autosize=True,
            margin=dict(l=50, r=50, t=50, b=50, pad=10),
        )

        # fig2 = fig2.to_html(full_html=False, include_plotlyjs=False)

        # fig1.show()
        # fig2.show()

        return {
            'tip_vs_pressure': fig1,  # plot1_html,
            'workspace': fig2  # plot2_html
        }

    def prioritized_loc(self, position, priority):
        if priority == "x_cor":
            return position[0]
        elif priority == "z_cor":
            return position[2]
        else:
            return math.hypot(position[0], position[2])

    def inverse_kinematics(self, p_target, priority):

        comp_power = 10

        if p_target == self.default_ee:
            return p_target, 0.0

        print(p_target, priority)
        if p_target[0] >= 0:
            delta_p_guess = 40e3
        else:
            delta_p_guess = -40e3

        self.pressure_to_moment(delta_p_guess, 0)
        self.segment_calculations_post()
        p_ee_guess = self.p_ee

        loc_target = self.prioritized_loc(p_target, priority)

        p_cur = delta_p_guess
        loc_cur = self.prioritized_loc(p_ee_guess, priority)
        p_prev = 0.0
        loc_prev = self.prioritized_loc(self.default_ee, priority)

        iter_ = 0
        n = 50

        closest = float('inf')
        closest_diff = float('inf')
        delta_p_closest = 0.0

        default_return = [self.p_ee, p_prev]

        while iter_ <= n:
            # Iteration 0, x
            # Check for convergence
            f_deltap = loc_cur - loc_target
            print(abs(f_deltap))

            if abs(f_deltap) < abs(closest_diff):
                closest = self.p_ee
                closest_diff = f_deltap
                delta_p_closest = p_cur
            if abs(f_deltap) < 1 * (10 ** (-comp_power)):
                return closest, delta_p_closest

            # Get "Current"
            f_prime = (loc_cur - loc_prev) / (p_cur - p_prev)
            p_guess = p_cur - (f_deltap / f_prime)

            self.pressure_to_moment(p_guess, 0)
            self.segment_calculations_post()
            p_prev = p_cur
            loc_prev = loc_cur
            p_cur = p_guess
            loc_cur = self.prioritized_loc(self.p_ee, priority)

            variables = [p_prev, loc_prev, p_cur, loc_cur]
            for vari in variables:
                if math.isinf(vari) or math.isnan(vari):
                    # print("returning default")
                    return default_return
            default_return = [self.p_ee, p_prev]

            # print(f"iter {iter_} - Current x: {loc_cur} @ P {p_cur}")

            iter_ += 1
        print(f"Closest x: {loc_cur} @ P {p_cur}")
        return self.p_ee, delta_p_closest

    def plot_bellows_movement(self, final_dp, length_units='base', pressure_units='base'):
        """
        Get segment data for each step from 0 delta p to the final delta p
         and create a series of plots that can be put together to show how the bellows is moving
        :param final_dp:
        :param length_units:
        :param pressure_units:
        :return:
        """
        n_steps = 40
        pressures = np.linspace(0, final_dp, n_steps)

        frames = []

        length_label = get_length_label(length_units)
        pressure_label = get_pressure_label(pressure_units)

        # store shapes for frames
        bellows_shapes = []

        # for axis limits
        all_x = []
        all_z = []

        self.segment_passed = [True] * len(self.segments)
        self.segment_progress = []

        # Track all intersections that occur during motion
        self.motion_intersections = {i: set() for i in range(len(self.segments))}

        for dp in pressures:
            if round(dp, 7) == 0.0:
                xs = [0.0] + [0.0] * len(self.segments["x"])
                zs = [0.0] + list(np.cumsum(self.segments["length_pre"]))
                self.segment_progress.append(self.segment_passed.copy())
            else:
                # Apply pressure
                self.pressure_to_moment(dp, 0)
                self.segment_calculations_post()

                # Extract full centerline coordinates (including base)
                xs = [0.0] + list(self.segments["x"])
                zs = [0.0] + list(self.segments["z"])

                clipping_passed = [(int(a) == 0) for a in self.segments['clipping']]
                valid_angle_passed = list(self.segments['valid_angle'])

                # Record any intersections that occurred at this pressure level
                for idx in range(len(self.segments)):
                    clip_partner = int(self.segments.loc[idx, 'clipping'])
                    if clip_partner != 0:
                        # Add bidirectional intersection record
                        self.motion_intersections[idx].add(clip_partner)
                        self.motion_intersections[clip_partner].add(idx)

                # Update segment_passed: once False, always False
                for idx in range(len(self.segment_passed)):
                    # If it was already False, keep it False
                    # If it's currently True, check if it should become False
                    if self.segment_passed[idx]:
                        self.segment_passed[idx] = valid_angle_passed[idx] and clipping_passed[idx]

                self.segment_progress.append(self.segment_passed.copy())

            # Convert to user display units
            xs_display = [metric_system(x, 'base', length_units) for x in xs]
            zs_display = [metric_system(z, 'base', length_units) for z in zs]

            bellows_shapes.append((xs_display, zs_display, dp))
            all_x.extend(xs_display)
            all_z.extend(zs_display)

        xs0, zs0, dp0 = bellows_shapes[0]

        # Axis limits
        if self.sweep_max_x:
            x_min = -self.sweep_max_x
            x_max = self.sweep_max_x
            z_max = self.sweep_max_z
            z_min = self.sweep_min_z
        else:
            max_x = max(abs(min(all_x)), abs(max(all_x)))
            max_z = max(abs(min(all_z)), abs(max(all_z)))
            pad = 0.1 * max(max_x, max_z)
            x_min = -max_x - pad
            x_max = max_x + pad
            z_min = -pad
            z_max = max_z + pad

        fig = go.Figure()

        # Create trace with segment coloring
        initial_traces = self.get_segment_trace(xs0, zs0, -1)
        for trace in initial_traces:
            fig.add_trace(trace)

        # Create "animation" frames
        for i, (xs_frame, zs_frame, dp_frame) in enumerate(bellows_shapes):
            frame_traces = self.get_segment_trace(xs_frame, zs_frame, i)
            frames.append(go.Frame(data=frame_traces, name=str(i)))

        fig.update(frames=frames)

        # Slider + Buttons
        steps = []
        for i, dp in enumerate(pressures):
            step = dict(
                method="animate",
                args=[
                    [str(i)],
                    dict(mode="immediate",
                         frame=dict(duration=50, redraw=True),
                         transition=dict(duration=0))
                ],
                label=f"{metric_system(dp, 'base', pressure_units):.1f}"
            )
            steps.append(step)

        sliders = [dict(
            active=0,
            pad={"t": 40},
            currentvalue={
                "prefix": f"Δp ({pressure_label}) = ",
                "font": {"size": 16, "color": "#00ff9d"}
            },
            steps=steps
        )]

        fig.update_layout(
            title={
                'text': 'Bellows Movement Animation',
                'font': {'size': 20, 'color': '#00ff9d', 'family': 'JetBrains Mono'}
            },
            xaxis=dict(
                range=[x_min, x_max],
                title=f'X-Position ({length_label})'
            ),
            yaxis=dict(
                range=[z_min, z_max],
                title=f'Z-Position ({length_label})',
                scaleanchor='x',   # same physical scale as x
                scaleratio=1
            ),
            template='plotly_dark',
            paper_bgcolor='#141b24',
            plot_bgcolor='#0a0e12',
            font=dict(color='#e8f0ff'),
            updatemenus=[dict(
                type="buttons",
                direction="left",
                x=0.58,
                y=-0.50,
                pad={"r": 10, "t": 10},
                showactive=False,
                buttons=[
                    dict(label="▶︎",
                         method="animate",
                         args=[None,
                               dict(frame=dict(duration=50, redraw=True),
                                    transition=dict(duration=0),
                                    fromcurrent=True,
                                    mode='immediate')]),
                    dict(label="❚❚",
                         method="animate",
                         args=[[None],
                               dict(frame=dict(duration=0, redraw=False),
                                    mode="immediate")])
                ]
            )],
            sliders=sliders
        )

        # fig.show()

        return fig

    def get_segment_trace(self, xs, zs, i):
        """
        Create colored line segments based on angle threshold
        """
        traces = []

        for idx in range(len(self.segments)):
            if i < 0 or i >= len(self.segment_progress):
                color = '#00ff9d'  # Green for normal
            elif not self.segment_progress[i][idx]:
                color = '#ff0000'  # Red for failed a check
            else:
                color = '#00ff9d'  # Green for normal

            # Create hover text with segment information
            hover_text = f'<b>Segment {idx + 1}</b><br>'
            hover_text += f'Start: ({xs[idx]:.2f}, {zs[idx]:.2f})<br>'
            hover_text += f'End: ({xs[idx + 1]:.2f}, {zs[idx + 1]:.2f})<br>'

            # Add validation status if available
            if (i >= 0) and (i < len(self.segment_progress)):
                status = 'Passed' if self.segment_progress[i][idx] else 'Failed'
                hover_text += f'Status: {status}'

            # Create a trace for this segment
            trace = go.Scatter(
                x=[xs[idx], xs[idx + 1]],
                y=[zs[idx], zs[idx + 1]],
                mode='lines+markers',
                line=dict(width=4, color=color),
                marker=dict(size=8, color=color),
                text=hover_text,
                hoverinfo='text',
                showlegend=False
            )
            traces.append(trace)

        return traces

    def plot_bellows(self, length_units='base'):
        """
        Generate interactive bellows position plot using Plotly
        """

        # # Matplotlib
        # plt.figure(figsize=(7, 5))
        # plt.plot([0.0] + list(self.segments["x"]), [0.0] + list(self.segments["z"]))
        # plt.xlim([-0.2, 0.2])
        # plt.xlabel("X-Position")
        # plt.ylim([-0.2, 0.2])
        # plt.ylabel("Z-Position")
        # plt.title("Current Bellows Position")
        # plt.grid(True)
        # plt.show()

        # Plotly
        fig = go.Figure()

        # Convert coordinates to display units
        x_coords = [0.0] + list(self.segments["x"])
        z_coords = [0.0] + list(self.segments["z"])

        x_coords_display = [metric_system(x, 'base', length_units) for x in x_coords]
        z_coords_display = [metric_system(z, 'base', length_units) for z in z_coords]

        length_label = get_length_label(length_units)

        # Create segment_passed based on current validation state
        self.segment_passed = []
        for idx in range(len(self.segments)):
            clipping_passed = (int(self.segments.loc[idx, 'clipping']) == 0)
            angle_passed = self.segments.loc[idx, 'valid_angle']
            self.segment_passed.append(angle_passed and clipping_passed)

        # Create a single-frame segment_progress for get_segment_trace
        self.segment_progress = [self.segment_passed]

        # Use get_segment_trace to create colored segments
        segment_traces = self.get_segment_trace(x_coords_display, z_coords_display, 0)

        for trace in segment_traces:
            fig.add_trace(trace)

        # Calculate axis limits in display units
        if self.sweep_max_x:
            x_lims = self.sweep_max_x
            z_max = self.sweep_max_z
            z_min = self.sweep_min_z
        else:
            x_lims = z_max = z_min = metric_system(self.sum_prestrainL * 1.1, 'base', length_units)

        fig.update_layout(
            title={
                'text': 'Current Bellows Position',
                'font': {'size': 18, 'color': '#00ff9d', 'family': 'JetBrains Mono'}
            },
            xaxis_title=f'X-Position / Lateral ({length_label})',
            yaxis_title=f'Z-Position / Height ({length_label})',
            xaxis=dict(range=[-x_lims, x_lims]),  # X can bend left/right
            yaxis=dict(range=[z_min, z_max]),  # Z starts at 0 and extends upward
            hovermode='closest',
            template='plotly_dark',
            paper_bgcolor='#141b24',
            plot_bgcolor='#0a0e12',
            font=dict(color='#e8f0ff', family='IBM Plex Sans'),
            autosize=True,
            margin=dict(l=60, r=30, t=80, b=60)
        )

        return fig  # .to_html(full_html=False, include_plotlyjs=False)

    def get_segments_display(self, length_units='base'):
        """
        Get segments dataframe with values converted to display units
        """
        from fcn_metric import metric_system

        # Create a copy of the segments dataframe
        segments_display = self.segments.copy(deep=True)

        # Convert length-based columns
        length_columns = ['length', 'radius_out', 'radius_in', 'wall_thickness', 'length_pre', 'x', 'y', 'z']
        for col in length_columns:
            if col in segments_display.columns:
                segments_display[col] = segments_display[col].apply(
                    lambda x: metric_system(x, 'base', length_units)
                )

        # Curvature needs inverse conversion (1/length)
        if 'curvature' in segments_display.columns:
            segments_display['curvature'] = segments_display['curvature'].apply(
                lambda x: metric_system(x, length_units, 'base')  # Note: reversed order
            )

        # Rho (radius of curvature) is a length
        if 'rho' in segments_display.columns:
            segments_display['rho'] = segments_display['rho'].apply(
                lambda x: metric_system(x, 'base', length_units)
            )

        # Second moment of area (length^4)
        if 'I' in segments_display.columns:
            conversion_factor = metric_system(1.0, 'base', length_units) ** 4
            segments_display['I'] = segments_display['I'] * conversion_factor

        return segments_display


def get_pressure_label(unit):
    """Get output unit labels"""
    labels = {
        'tera': 'TPa',
        'giga': 'GPa',
        'mega': 'MPa',
        'kilo': 'kPa',
        'hecto': 'hPa',
        'deca': 'daPa',
        'base': 'Pa',
        'deci': 'dPa',
        'centi': 'cPa',
        'milli': 'mPa',
        'micro': 'μPa',
        'nano': 'nPa',
        'pico': 'pPa'
    }
    return labels.get(unit, 'Pa')


def get_length_label(unit):
    """Get output unit labels"""
    labels = {
        'tera': 'Tm',
        'giga': 'Gm',
        'mega': 'Mm',
        'kilo': 'km',
        'hecto': 'hm',
        'deca': 'dam',
        'base': 'm',
        'deci': 'dm',
        'centi': 'cm',
        'milli': 'mm',
        'micro': 'μm',
        'nano': 'nm',
        'pico': 'pm'
    }
    return labels.get(unit, 'm')
