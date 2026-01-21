// Unit label mapping - all metric prefixes
const lengthUnitLabels = {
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
};

const pressureUnitLabels = {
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
};

let segmentCount = 0;

// Update unit labels when unit system changes
function updateUnits() {
    const lengthUnit = document.getElementById('lengthUnits').value;
    const pressureUnit = document.getElementById('pressureUnits').value;

    const lengthLabel = lengthUnitLabels[lengthUnit];
    const pressureLabel = pressureUnitLabels[pressureUnit];

    // Update channel geometry units
    document.getElementById('channelRadUnit').textContent = `(${lengthLabel})`;
    document.getElementById('septumThicknessUnit').textContent = `(${lengthLabel})`;

    // Update pressure limit units
    document.getElementById('maxPressure').textContent = `(${pressureLabel})`;

    // Update forward kinematics pressure units
    document.getElementById('chanAPressureUnit').textContent = `(${pressureLabel})`;
    document.getElementById('chanBPressureUnit').textContent = `(${pressureLabel})`;

    // Update inverse kinematics position units
    document.getElementById('targetXUnit').textContent = `(${lengthLabel})`;
    document.getElementById('targetZUnit').textContent = `(${lengthLabel})`;

    // Update segment table header units
    document.getElementById('segmentLengthUnit').textContent = `(${lengthLabel})`;
    document.getElementById('segmentRadiusUnit').textContent = `(${lengthLabel})`;
    document.getElementById('segmentThicknessUnit').textContent = `(${lengthLabel})`;

}

function toggleCustomMaterial() {
    const materialType = document.getElementById('materialType').value;
    const customSection = document.getElementById('customMaterialSection');

    if (materialType === 'Custom') {
        customSection.style.display = 'block';
    } else {
        customSection.style.display = 'none';
    }
}

function toggleKinematicsMode() {
    const mode = document.getElementById('kinematicsMode').value;
    const forwardSection = document.getElementById('forwardKinematicsSection');
    const inverseSection = document.getElementById('inverseKinematicsSection');

    if (mode === 'forward') {
        forwardSection.style.display = 'block';
        inverseSection.style.display = 'none';
    } else {
        forwardSection.style.display = 'none';
        inverseSection.style.display = 'block';
    }
}

// Initialize with default segments
function initializeDefaultSegments() {
    const defaultSegments = [
        { length: 40, radius: 8, thickness: 1 },
        { length: 50, radius: 10, thickness: 1 },
        { length: 40, radius: 10, thickness: 1 },
        { length: 50, radius: 10, thickness: 1.5 },
        { length: 30, radius: 6, thickness: 1 }
    ];

    defaultSegments.forEach(seg => {
        addSegment(seg.length, seg.radius, seg.thickness);
    });
}

function addSegment(length = 40, radius = 8, thickness = 1) {
    segmentCount++;
    const tbody = document.getElementById('segmentTableBody');

    const row = document.createElement('tr');
    row.id = `segment-row-${segmentCount}`;
    row.dataset.segmentId = segmentCount;

    row.innerHTML = `
        <td class="segment-number">${segmentCount}</td>
        <td><input type="number" class="table-input seg-length" value="${length}" step="1" min="0"></td>
        <td><input type="number" class="table-input seg-radius" value="${radius}" step="0.1" min="0"></td>
        <td><input type="number" class="table-input seg-thickness" value="${thickness}" step="0.1" min="0"></td>
        <td class="action-cell">
            <button class="icon-btn" onclick="moveRowUp(${segmentCount})" title="Move up">↑</button>
            <button class="icon-btn" onclick="moveRowDown(${segmentCount})" title="Move down">↓</button>
            <button class="icon-btn clone-btn" onclick="cloneRow(${segmentCount})" title="Clone">⎘</button>
            <button class="icon-btn delete-btn" onclick="deleteRow(${segmentCount})" title="Delete">×</button>
        </td>
    `;

    tbody.appendChild(row);
    renumberRows();

    // Add validation listeners to segment inputs
    const radiusInput = row.querySelector('.seg-radius');
    const thicknessInput = row.querySelector('.seg-thickness');

    radiusInput.addEventListener('input', () => validateSegmentRow(row));
    thicknessInput.addEventListener('input', () => validateSegmentRow(row));

}

function deleteRow(id) {
    const row = document.getElementById(`segment-row-${id}`);
    if (row) {
        const tbody = document.getElementById('segmentTableBody');
        if (tbody.children.length <= 1) {
            showStatus('Cannot delete the last segment', 'error');
            return;
        }
        row.style.animation = 'fadeOut 0.2s ease-out';
        setTimeout(() => {
            row.remove();
            renumberRows();
        }, 200);
    }
}

function cloneRow(id) {
    const row = document.getElementById(`segment-row-${id}`);
    if (row) {
        const length = row.querySelector('.seg-length').value;
        const radius = row.querySelector('.seg-radius').value;
        const thickness = row.querySelector('.seg-thickness').value;

        segmentCount++;
        const tbody = document.getElementById('segmentTableBody');

        const newRow = document.createElement('tr');
        newRow.id = `segment-row-${segmentCount}`;
        newRow.dataset.segmentId = segmentCount;

        newRow.innerHTML = `
            <td class="segment-number">${segmentCount}</td>
            <td><input type="number" class="table-input seg-length" value="${length}" step="1" min="0"></td>
            <td><input type="number" class="table-input seg-radius" value="${radius}" step="0.1" min="0"></td>
            <td><input type="number" class="table-input seg-thickness" value="${thickness}" step="0.1" min="0"></td>
            <td class="action-cell">
                <button class="icon-btn" onclick="moveRowUp(${segmentCount})" title="Move up">↑</button>
                <button class="icon-btn" onclick="moveRowDown(${segmentCount})" title="Move down">↓</button>
                <button class="icon-btn clone-btn" onclick="cloneRow(${segmentCount})" title="Clone">⎘</button>
                <button class="icon-btn delete-btn" onclick="deleteRow(${segmentCount})" title="Delete">×</button>
            </td>
        `;

        // Insert after the current row
        row.insertAdjacentElement('afterend', newRow);
        renumberRows();

        // Highlight the new row briefly
        newRow.style.animation = 'highlightRow 0.5s ease-out';
    }
}

function moveRowUp(id) {
    const row = document.getElementById(`segment-row-${id}`);
    if (row && row.previousElementSibling) {
        row.parentNode.insertBefore(row, row.previousElementSibling);
        renumberRows();
        row.style.animation = 'highlightRow 0.3s ease-out';
    }
}

function moveRowDown(id) {
    const row = document.getElementById(`segment-row-${id}`);
    if (row && row.nextElementSibling) {
        row.parentNode.insertBefore(row.nextElementSibling, row);
        renumberRows();
        row.style.animation = 'highlightRow 0.3s ease-out';
    }
}

function renumberRows() {
    const rows = document.querySelectorAll('#segmentTableBody tr');
    rows.forEach((row, index) => {
        row.querySelector('.segment-number').textContent = index + 1;
    });
}

function showStatus(message, type = 'info') {
    const container = document.getElementById('statusContainer');
    const statusDiv = document.createElement('div');
    statusDiv.className = `status-message status-${type}`;
    statusDiv.textContent = message;
    container.innerHTML = '';
    container.appendChild(statusDiv);

    // Only auto-fade success and info messages, keep errors visible
    if (type !== 'error') {
        setTimeout(() => {
            statusDiv.style.animation = 'fadeOut 0.3s ease-out';
            setTimeout(() => statusDiv.remove(), 300);
        }, 5000);
    }
}

async function runSimulation() {
    // Validate geometry first
    if (!validateChannelGeometry()) {
        return;
    }

    const kinematicsMode = document.getElementById('kinematicsMode').value;
    const materialType = document.getElementById('materialType').value;
    const modelType = document.getElementById('modelType').value;
    const lengthUnits = document.getElementById('lengthUnits').value;
    const pressureUnits = document.getElementById('pressureUnits').value;
    const channelRad = document.getElementById('channelRad').value;
    const septumThickness = document.getElementById('septumThickness').value;
    const maxAngle = document.getElementById('maxAngle').value;
    const minAdjAngle = document.getElementById('minAdjAngle').value;
    const maxPressure = document.getElementById('max_p').value;

    // Gather segments
    const segments = [];
    const rows = document.querySelectorAll('#segmentTableBody tr');

    if (rows.length === 0) {
        showStatus('Please add at least one segment', 'error');
        return;
    }

    rows.forEach(row => {
        const length = parseFloat(row.querySelector('.seg-length').value);
        const radius = parseFloat(row.querySelector('.seg-radius').value);
        const thickness = parseFloat(row.querySelector('.seg-thickness').value);

        segments.push({
            length: length,
            outer_radius: radius,
            wall_thickness: thickness
        });
    });

    showStatus('Running simulation...', 'info');

    // Prepare data
    const data = {
        kinematicsMode: kinematicsMode,
        materialType: materialType,
        modelType: modelType,
        lengthUnits: lengthUnits,
        pressureUnits: pressureUnits,
        channelRad: channelRad,
        septumThickness: septumThickness,
        maxAngle: maxAngle,
        minAdjAngle: minAdjAngle,
        max_p: maxPressure,
        segments: segments
    };

    // Handle custom material
    if (materialType === 'Custom') {
        const customName = document.getElementById('customMaterialName').value || 'Custom Material';
        data.customMaterial = {
            name: customName,
            "Ax-Pre-Strain": parseFloat(document.getElementById('customAxPreStrain').value),
            "K": parseFloat(document.getElementById('customK').value),
            "v": parseFloat(document.getElementById('customV').value),
            "neo-hookean": {
                "neo_shear_modulus": parseFloat(document.getElementById('customNeoShear').value)
            },
            "mooney-rivlin": {
                "C_10": parseFloat(document.getElementById('customC10').value),
                "C_01": parseFloat(document.getElementById('customC01').value)
            },
            "ogden": {
                "mu1": parseFloat(document.getElementById('customMu1').value),
                "alpha1": parseFloat(document.getElementById('customAlpha1').value)
            }
        };
    }

    // Add mode-specific fields
    if (kinematicsMode === 'forward') {
        data.chanA_p = document.getElementById('chanA_p').value;
        data.chanB_p = document.getElementById('chanB_p').value;
    } else {
        data.target_x = document.getElementById('target_x').value;
        data.target_z = document.getElementById('target_z').value;
        data.ikPriority = document.getElementById('ikPriority').value;
    }

    try {
        const response = await fetch('/simulate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showStatus('Simulation complete!', 'success');
            updateResults(result);
        } else {
            showStatus(`Error: ${result.error}`, 'error');
        }
    } catch (error) {
        showStatus(`Network error: ${error.message}`, 'error');
    }
}

function formatMatrix(matrix) {
    console.log('formatMatrix called with:', matrix);
    // matrix is a 4x4 nested array
    if (!matrix || !Array.isArray(matrix) || matrix.length !== 4) {
        console.error('Invalid matrix format:', matrix);
        return '<p style="color: #ff7849;">Invalid matrix format</p>';
    }

    let html = '<h4>Transformation Matrix</h4>';
    html += '<table>';
//    html += '<thead><tr><th>Row</th><th>Col 1</th><th>Col 2</th><th>Col 3</th><th>Col 4</th></tr></thead>';
    html += '<tbody>';

    for (let i = 0; i < 4; i++) {
        html += '<tr>';
        html += `<td><strong>${i + 1}</strong></td>`;
        for (let j = 0; j < 4; j++) {
            const value = matrix[i][j];
            const formatted = Math.abs(value) < 0.0001 ? '0.0000' : value.toFixed(4);
            html += `<td>${formatted}</td>`;
        }
        html += '</tr>';
    }

    html += '</tbody></table>';
    return html;
}

function updateResults(result) {
    // Button
    window.lastResult = result;
    // Update material properties card
    document.getElementById('materialProps').innerHTML = `
        <table>
            <tr>
                <td><strong>Material:</strong></td>
                <td>${result.material}</td>
            </tr>
            <tr>
                <td><strong>Model:</strong></td>
                <td>${result.model}</td>
            </tr>
            <tr>
                <td><strong>Δp:</strong></td>
                <td>${result.delta_p.toFixed(2)} ${result.pressure_unit_label}</td>
            </tr>
        </table>
    `;
    // Update design validation
    document.getElementById('designValidation').innerHTML = `
        <table>
            <tr>
                <td><strong>Perfect Incompressibility:</strong></td>
                <td style="color: ${result.validations['Incompressibility'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Incompressibility']}
                </td>
            </tr>
            <tr>
                <td><strong>Thin Wall:</strong></td>
                <td style="color: ${result.validations['Thin Wall Assumption'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Thin Wall Assumption']}
                </td>
            </tr>
            <tr>
                <td><strong>Arc Length Conservation:</strong></td>
                <td style="color: ${result.validations['Arc Length Conservation'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Arc Length Conservation']}
                </td>
            </tr>
            <tr>
                <td><strong>Segment Curvature:</strong></td>
                <td style="color: ${result.validations['Curvature'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Curvature']}
                </td>
            </tr>
            <tr>
                <td><strong>Min Adjacent Angle Check:</strong></td>
                <td style="color: ${result.validations['Min Angle Check'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Min Angle Check']}
                </td>
            </tr>
            <tr>
                <td><strong>Final Position Segment Clipping:</strong></td>
                <td style="color: ${result.validations['Segment Self-Crossing'].startsWith('Passed') ? '#00ff9d' : '#ff7849'}">
                    ${result.validations['Segment Self-Crossing']}
                </td>
            </tr>
        </table>
    `;

    // Update end effector (left side)
    document.getElementById('endEffector').innerHTML = `
        <h4>Position</h4>
        <table>
            <tr>
                <td><strong>X:</strong></td>
                <td>${result.end_effector[0].toFixed(3)} ± ${result.uncertainty.x_std.toFixed(3)} ${result.length_unit_label}</td>
            </tr>
            <tr>
                <td><strong>Y:</strong></td>
                <td>${result.end_effector[1].toFixed(3)} ${result.length_unit_label}</td>
            </tr>
            <tr>
                <td><strong>Z:</strong></td>
                <td>${result.end_effector[2].toFixed(3)} ± ${result.uncertainty.z_std.toFixed(3)} ${result.length_unit_label}</td>
            </tr>
        </table>
    `;

    // Update transformation matrix (right side)
    document.getElementById('transformMatrix').innerHTML = formatMatrix(result.final_transform);

    // Update segment table
    let segmentHTML = `
        <div class="table-container">
            <h3>No Pressure</h3>
            <table>
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Length (${result.length_unit_label})</th>
                        <th>Radius (Outer) (${result.length_unit_label})</th>
                        <th>Thickness (${result.length_unit_label})</th>
                        <th>Radius (Inner) (${result.length_unit_label})</th>
                        <th>I (${result.length_unit_label}<sup>4</sup>)</th>
                        <th>Length (Pre-Strained) (${result.length_unit_label})</th>
                    </tr>
                </thead>
                <tbody>
    `;

    result.segments.forEach((seg, i) => {
        segmentHTML += `
            <tr>
                <td>${i + 1}</td>
                <td>${seg.length.toFixed(4)}</td>
                <td>${seg.radius_out.toFixed(4)}</td>
                <td>${seg.wall_thickness.toFixed(4)}</td>
                <td>${seg.radius_in.toFixed(4)}</td>
                <td>${seg.I.toFixed(4)}</td>
                <td>${seg.length_pre.toFixed(4)}</td>
            </tr>
        `;
    });

    segmentHTML += `
                </tbody>
            </table>
            <h3>Pressurized</h3>
            <table>
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Curvature (1/${result.length_unit_label})</th>
                        <th>Rho (${result.length_unit_label})</th>
                        <th>Angle (°)</th>
                        <th>Bending Strain</th>
                        <th>Total Strain</th>
                    </tr>
                </thead>
                <tbody>
    `;

    result.segments.forEach((seg, i) => {
        segmentHTML += `
            <tr>
                <td>${i + 1}</td>
                <td>${seg.curvature.toFixed(4)}</td>
                <td>${seg.rho.toFixed(4)}</td>
                <td>${seg.arc_angle_deg.toFixed(2)}</td>
                <td>${seg.bending_strain.toFixed(4)}</td>
                <td>${seg.total_strain.toFixed(4)}</td>
            </tr>
        `;
    });

    segmentHTML += '</tbody></table></div>';
    document.getElementById('segmentTable').innerHTML = segmentHTML;

    var plot_config = {responsive: true}
    // Update bellows visualization
    document.getElementById('visualization').innerHTML = '';
    // Plotly.newPlot('visualization', result.bellows_plot.data, result.bellows_plot.layout, plot_config);

    Plotly.newPlot(
        'visualization',
        result.bellows_plot.data,
        result.bellows_plot.layout,
        plot_config
    ).then(function() {
        if (result.bellows_plot.frames && result.bellows_plot.frames.length) {
            Plotly.addFrames('visualization', result.bellows_plot.frames);
        }
    });

    // Add sweep plots
    document.getElementById('tipVsPressurePlot').innerHTML = '';
    document.getElementById('workspacePlot').innerHTML = '';
    Plotly.newPlot('tipVsPressurePlot', result.sweep_plots.tip_vs_pressure.data, result.sweep_plots.tip_vs_pressure.layout, plot_config);
    Plotly.newPlot('workspacePlot', result.sweep_plots.workspace.data, result.sweep_plots.workspace.layout, plot_config);

    // Scroll to results
    document.querySelector('.results-panel').scrollIntoView({ behavior: 'smooth', block: 'start' });

    document.getElementById('generateReportBtn').style.display = 'block';
}

async function saveCustomMaterial() {
    const materialName = document.getElementById('customMaterialName').value.trim();

    if (!materialName) {
        showStatus('Please enter a material name', 'error');
        return;
    }

    const customMaterial = {
        name: materialName,
        "Ax-Pre-Strain": parseFloat(document.getElementById('customAxPreStrain').value),
        "K": parseFloat(document.getElementById('customK').value),
        "v": parseFloat(document.getElementById('customV').value),
        "neo-hookean": {
            "neo_shear_modulus": parseFloat(document.getElementById('customNeoShear').value)
        },
        "mooney-rivlin": {
            "C_10": parseFloat(document.getElementById('customC10').value),
            "C_01": parseFloat(document.getElementById('customC01').value)
        },
        "ogden": {
            "mu1": parseFloat(document.getElementById('customMu1').value),
            "alpha1": parseFloat(document.getElementById('customAlpha1').value)
        }
    };

    try {
        const response = await fetch('/save_material', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(customMaterial)
        });

        const result = await response.json();

        if (result.success) {
            showStatus(`Material "${materialName}" saved successfully!`, 'success');
            // Refresh the material dropdown to include the new material
            await loadMaterials();
        } else {
            showStatus(`Error: ${result.error}`, 'error');
        }
    } catch (error) {
        showStatus(`Network error: ${error.message}`, 'error');
    }
}

async function loadMaterials() {
    try {
        const response = await fetch('/get_materials');
        const materials = await response.json();

        const select = document.getElementById('materialType');
        const currentValue = select.value;

        // Clear existing options except Custom
        select.innerHTML = '';

        // Add all materials from the JSON
        Object.keys(materials).forEach(matName => {
            const option = document.createElement('option');
            option.value = matName;
            option.textContent = matName;
            select.appendChild(option);
        });

        // Add Custom option at the end
        const customOption = document.createElement('option');
        customOption.value = 'Custom';
        customOption.textContent = 'Custom Material';
        select.appendChild(customOption);

        // Restore previous selection if it still exists
        if (Array.from(select.options).some(opt => opt.value === currentValue)) {
            select.value = currentValue;
        }

    } catch (error) {
        console.error('Error loading materials:', error);
    }
}

// Report Generation Functions
async function generateReport() {
    if (!window.lastResult) {
        showStatus('No simulation results available. Please run a simulation first.', 'error');
        return;
    }

    showStatus('Generating report...', 'info');

    const result = window.lastResult;

    try {
        // Get plots as images with light theme
        // Create a temp div for the report version of the bellows plt
        // theres got to be a better way but idk what it is
        const tempDiv = document.createElement('div');
        tempDiv.id = 'temp-bellows-report';
        tempDiv.style.display = 'none';
        document.body.appendChild(tempDiv);

        // Plot the report version
        Plotly.newPlot(tempDiv, result.bellows_plot_report.data, result.bellows_plot_report.layout, {responsive: true});

        // Capture the image
        const bellowsImg = await capturePlotAsImage('temp-bellows-report');

        // Clean up
        document.body.removeChild(tempDiv);

        const workspaceImg = await capturePlotAsImage('workspacePlot');
        const tipPressureImg = await capturePlotAsImage('tipVsPressurePlot');

        // Get input parameters
        const kinematicsMode = document.getElementById('kinematicsMode').value;
        const channelRad = parseFloat(document.getElementById('channelRad').value);
        const septumThickness = parseFloat(document.getElementById('septumThickness').value);
        const maxAngle = parseFloat(document.getElementById('maxAngle').value);
        const minAdjAngle = parseFloat(document.getElementById('minAdjAngle').value);
        const maxPressure = parseFloat(document.getElementById('max_p').value);

        // Get mode-specific inputs
        let modeInputs = {};
        if (kinematicsMode === 'forward') {
            modeInputs = {
                mode: 'Forward Kinematics',
                chanA_p: parseFloat(document.getElementById('chanA_p').value),
                chanB_p: parseFloat(document.getElementById('chanB_p').value)
            };
        } else {
            modeInputs = {
                mode: 'Inverse Kinematics',
                target_x: parseFloat(document.getElementById('target_x').value),
                target_z: parseFloat(document.getElementById('target_z').value),
                priority: document.getElementById('ikPriority').options[document.getElementById('ikPriority').selectedIndex].text
            };
        }

        // Gather segment inputs
        const inputSegments = [];
        const rows = document.querySelectorAll('#segmentTableBody tr');
        rows.forEach(row => {
            inputSegments.push({
                length: parseFloat(row.querySelector('.seg-length').value),
                outer_radius: parseFloat(row.querySelector('.seg-radius').value),
                wall_thickness: parseFloat(row.querySelector('.seg-thickness').value)
            });
        });

        // Prepare report data
        const reportData = {
            material: result.material,
            model: result.model,
            delta_p: result.delta_p,
            pressure_unit_label: result.pressure_unit_label,
            length_unit_label: result.length_unit_label,
            validations: result.validations,
            end_effector: result.end_effector,
            uncertainty: result.uncertainty,
            final_transform: result.final_transform,
            segments: result.segments,
            bellows_image: bellowsImg,
            workspace_image: workspaceImg,
            tip_pressure_image: tipPressureImg,
            inputs: {
                kinematics_mode: modeInputs,
                channel_radius: channelRad,
                septum_thickness: septumThickness,
                max_angle: maxAngle,
                min_adj_angle: minAdjAngle,
                max_pressure: maxPressure,
                input_segments: inputSegments
            }

        };

        // Send to backend to generate Word document
        const response = await fetch('/generate_report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(reportData)
        });

        if (!response.ok) {
            throw new Error('Failed to generate report');
        }

        // Download the generated document
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'Bellows_Kinematics_Report.docx';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);

        showStatus('Report generated successfully!', 'success');
    } catch (error) {
        showStatus(`Error generating report: ${error.message}`, 'error');
    }
}

async function capturePlotAsImage(plotId) {
    return new Promise((resolve, reject) => {
        const plotDiv = document.getElementById(plotId);
        if (!plotDiv || !plotDiv.querySelector('.plotly')) {
            resolve(null);
            return;
        }

        // Get current data and layout - make deep copies
        const currentData = JSON.parse(JSON.stringify(plotDiv.data));
        const currentLayout = JSON.parse(JSON.stringify(plotDiv.layout));

        // Create light theme layout
        const lightLayout = JSON.parse(JSON.stringify(currentLayout));
        lightLayout.paper_bgcolor = 'white';
        lightLayout.plot_bgcolor = 'white';
        lightLayout.font = { ...lightLayout.font, color: 'black' };

        // Update legend for light theme
        if (lightLayout.legend) {
            lightLayout.legend.bgcolor = 'rgba(255, 255, 255, 0.8)';
            lightLayout.legend.bordercolor = '#999';
            lightLayout.legend.borderwidth = 1;
            lightLayout.legend.font = { ...lightLayout.legend.font, color: 'black', size: 30 };
        }

        // Update title
        if (lightLayout.title && typeof lightLayout.title === 'object') {
            lightLayout.title.font = { ...lightLayout.title.font, color: 'black', size: 30 };
        }

        // Update axes for 2D plots
        if (lightLayout.xaxis) {
            lightLayout.xaxis.gridcolor = '#e0e0e0';
            lightLayout.xaxis.zerolinecolor = '#999';
            lightLayout.xaxis.color = 'black';
            if (lightLayout.xaxis.title && typeof lightLayout.xaxis.title === 'object') {
                lightLayout.xaxis.title.font = { ...lightLayout.xaxis.title.font, color: 'black', size: 30 };
            }
            lightLayout.xaxis.tickfont = { color: 'black', size: 30 };
        }
        if (lightLayout.yaxis) {
            lightLayout.yaxis.gridcolor = '#e0e0e0';
            lightLayout.yaxis.zerolinecolor = '#999';
            lightLayout.yaxis.color = 'black';
            if (lightLayout.yaxis.title && typeof lightLayout.yaxis.title === 'object') {
                lightLayout.yaxis.title.font = { ...lightLayout.yaxis.title.font, color: 'black', size: 30 };
            }
            lightLayout.yaxis.tickfont = { color: 'black', size: 30 };
        }

        // Update scene for 3D plots
        if (lightLayout.scene) {
            lightLayout.scene.xaxis = {
                ...lightLayout.scene.xaxis,
                gridcolor: '#e0e0e0',
                zerolinecolor: '#999',
                color: 'black',
                backgroundcolor: 'white'
            };
            lightLayout.scene.yaxis = {
                ...lightLayout.scene.yaxis,
                gridcolor: '#e0e0e0',
                zerolinecolor: '#999',
                color: 'black',
                backgroundcolor: 'white'
            };
            lightLayout.scene.zaxis = {
                ...lightLayout.scene.zaxis,
                gridcolor: '#e0e0e0',
                zerolinecolor: '#999',
                color: 'black',
                backgroundcolor: 'white'
            };
        }

        // **Temporarily** update plot to light theme
        Plotly.react(plotId, currentData, lightLayout).then(() => {
            // Capture the image
            Plotly.toImage(plotId, {
                format: 'png',
                width: 1200,
                height: 800
            }).then(dataUrl => {
                // Restore original dark theme
                Plotly.react(plotId, currentData, currentLayout).then(() => {
                    resolve(dataUrl.split(',')[1]); // Return base64 data without header
                });
            }).catch(err => {
                // Restore dark theme even on error
                Plotly.react(plotId, currentData, currentLayout).then(() => {
                    reject(err);
                });
            });
        }).catch(err => {
            reject(err);
        });
    });
}

// Validation function for channel geometry constraints
function validateChannelGeometry() {
    const channelRad = parseFloat(document.getElementById('channelRad').value);
    const septumThickness = parseFloat(document.getElementById('septumThickness').value);

    // Get all segment rows
    const rows = document.querySelectorAll('#segmentTableBody tr');
    let minInnerRadius = Infinity;
    let violatingSegments = [];

    // Calculate minimum inner radius across all segments
    rows.forEach((row, index) => {
        const radius = parseFloat(row.querySelector('.seg-radius').value);
        const thickness = parseFloat(row.querySelector('.seg-thickness').value);
        const innerRadius = radius - thickness;

        // Only math if this innerRadius is smaller than the min seen so far
        if (innerRadius < minInnerRadius) {
            minInnerRadius = innerRadius;
        }

        // Check if this segment violates the constraint
        if (innerRadius < channelRad) {
            violatingSegments.push(index + 1);
        }
    });

    // Calculate required space for channels
    const requiredRadius = channelRad + septumThickness;

    // Display warning if constraint is violated
    if (violatingSegments.length > 0) {
        const message = `Warning: Segment(s) ${violatingSegments.join(', ')} have inner radius [Outer Radius (Ro) - Material Thickness (t)] smaller than channel radius.`;
        showStatus(message, 'error');
        return false;
    }

    return true;
}

// Add input event listeners to channel radius and septum thickness
function setupChannelGeometryValidation() {
    const channelRadInput = document.getElementById('channelRad');
    const septumInput = document.getElementById('septumThickness');

    channelRadInput.addEventListener('input', debounce(validateChannelGeometry, 500));
    septumInput.addEventListener('input', debounce(validateChannelGeometry, 500));
}

// Dont constantly validate, wait a bit
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Validate segment geometry when values change
function validateSegmentRow(row) {
    const radius = parseFloat(row.querySelector('.seg-radius').value);
    const thickness = parseFloat(row.querySelector('.seg-thickness').value);
    const channelRad = parseFloat(document.getElementById('channelRad').value);
    const septumThickness = parseFloat(document.getElementById('septumThickness').value);

    const innerRadius = radius - thickness;
    const requiredRadius = channelRad + septumThickness;

    // Visual feedback on the row
    if (innerRadius < requiredRadius) {
        row.style.backgroundColor = 'rgba(255, 120, 73, 0.1)';
        row.style.border = '1px solid var(--accent-orange)';
    } else {
        row.style.backgroundColor = '';
        row.style.border = '';
    }

    // Run validation
    validateChannelGeometry();
}

// Load materials when page loads
window.addEventListener('DOMContentLoaded', () => {
    initializeDefaultSegments();
    loadMaterials();
    setupChannelGeometryValidation();
});

