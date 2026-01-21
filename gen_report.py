from flask import request, send_file, jsonify, request, redirect
import json
import base64
import io
from datetime import datetime
from flask import Flask, render_template, url_for
# from class_bellows import *
import copy
import os


def generate_report_endpoint():
    """Flask route handler for /generate_report"""
    try:
        data = request.get_json()
        print("Received report request")

        # Create the report using Node.js and docx library
        docx_buffer = create_word_report(data)

        print("Report created successfully")

        # Send the file
        return send_file(
            io.BytesIO(docx_buffer),
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name='Bellows_Kinematics_Report.docx'
        )
    except Exception as e:
        print(f"Error in generate_report_endpoint: {str(e)}")  # Debug log
        import traceback
        traceback.print_exc()  # Print full stack trace
        return jsonify({'success': False, 'error': str(e)}), 500


def create_word_report(data):
    """Create Word document using Node.js docx library"""
    import subprocess
    import os

    # Get the directory
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Create a temp JavaScript file with the report generation code
    js_code = generate_report_js(data)

    # Create temp file in the project directory to access node_modules
    temp_js = os.path.join(script_dir, f'temp_report_{os.getpid()}.js')

    with open(temp_js, 'w', encoding='utf-8') as f:
        f.write(js_code)

    try:
        # Run JavaScript to generate the document from project directory
        result = subprocess.run(
            ['node', temp_js],
            capture_output=True,
            check=True,
            text=True,
            cwd=script_dir  # Run from project directory where node_modules is located!
        )

        # Read the generated document
        output_file = temp_js.replace('.js', '.docx')

        # Check if file was created
        if not os.path.exists(output_file):
            print(f"ERROR: Output file not created at {output_file}")
            print(f"Node stdout: {result.stdout}")
            print(f"Node stderr: {result.stderr}")
            raise Exception(f"Document file was not created. Node output: {result.stdout}, Errors: {result.stderr}")

        with open(output_file, 'rb') as f:
            buffer = f.read()

        # Clean up
        os.unlink(output_file)

        return buffer
    except subprocess.CalledProcessError as e:
        print(f"Node.js execution failed!")
        print(f"Return code: {e.returncode}")
        print(f"Stdout: {e.stdout}")
        print(f"Stderr: {e.stderr}")
        raise Exception(f"Node.js failed: {e.stderr}")
    except Exception as e:
        print(f"Error in create_word_report: {str(e)}")
        raise
    finally:
        if os.path.exists(temp_js):
            os.unlink(temp_js)


def generate_report_js(data):
    """Generate JavaScript code to create the Word document"""

    # Escape data for JSON embedding
    data_json = json.dumps(data)

    js_code = f"""
const {{ Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, 
        AlignmentType, BorderStyle, WidthType, ShadingType, HeadingLevel }} = require('docx');
const fs = require('fs');

const data = {data_json};

// Function to convert HTML line breaks to text runs with line breaks
function parseValidationText(text) {{
    // Split by <br> tags
    const parts = text.split(/<br\s*\/?>/gi);
    const runs = [];

    parts.forEach((part, index) => {{
        if (part.trim()) {{
            runs.push(new TextRun(part.trim()));
        }}
        // Add line break after each part except the last one
        if (index < parts.length - 1) {{
            runs.push(new TextRun({{ break: 1 }}));
        }}
    }});

    return runs;
}}

// Table border style
const tableBorder = {{ style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" }};
const cellBorders = {{ top: tableBorder, bottom: tableBorder, left: tableBorder, right: tableBorder }};

// Create document sections
const sections = [];

// Title
const children = [
    new Paragraph({{
        heading: HeadingLevel.TITLE,
        alignment: AlignmentType.CENTER,
        children: [new TextRun({{ text: "Bellows Kinematics Simulation Report", bold: true, size: 32 }})]
    }}),
    new Paragraph({{
        alignment: AlignmentType.CENTER,
        spacing: {{ after: 400 }},
        children: [new TextRun({{ text: `Generated on ${{new Date().toLocaleString()}}`, size: 20, italics: true }})]
    }}),
];

// Material Properties Section
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Material Properties", bold: true, size: 28 }})]
    }}),
    new Table({{
        columnWidths: [4680, 4680],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: [
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Material", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(data.material)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Model", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(data.model)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Pressure Differential (Δp)", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.delta_p.toFixed(2)}} ${{data.pressure_unit_label}}`)] }})]
                    }})
                ]
            }})
        ]
    }})
);

// Input Parameters Section
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Input Parameters", bold: true, size: 28 }})]
    }}),
    new Table({{
        columnWidths: [4680, 4680],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: [
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Analysis Mode", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(data.inputs.kinematics_mode.mode)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Channel Radius", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.channel_radius.toFixed(2)}} ${{data.length_unit_label}}`)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Septum Thickness", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.septum_thickness.toFixed(2)}} ${{data.length_unit_label}}`)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Minimum Bending Angle (Adjacent Segments)", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.min_adj_angle.toFixed(1)}}°`)] }})]
                    }})
                ]
            }}),

            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Maximum Bending Angle (Total Bellows)", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.max_angle.toFixed(1)}}°`)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Maximum Chamber Pressure", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.max_pressure.toFixed(1)}} ${{data.pressure_unit_label}}`)] }})]
                    }})
                ]
            }}),
            ...(data.inputs.kinematics_mode.chanA_p !== undefined ? [
                new TableRow({{
                    children: [
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun({{ text: "Channel A Pressure", bold: true }})] }})]
                        }}),
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.kinematics_mode.chanA_p.toFixed(1)}} ${{data.pressure_unit_label}}`)] }})]
                        }})
                    ]
                }}),
                new TableRow({{
                    children: [
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun({{ text: "Channel B Pressure", bold: true }})] }})]
                        }}),
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.kinematics_mode.chanB_p.toFixed(1)}} ${{data.pressure_unit_label}}`)] }})]
                        }})
                    ]
                }})
            ] : [
                new TableRow({{
                    children: [
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun({{ text: "Target X Position", bold: true }})] }})]
                        }}),
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.kinematics_mode.target_x.toFixed(2)}} ${{data.length_unit_label}}`)] }})]
                        }})
                    ]
                }}),
                new TableRow({{
                    children: [
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun({{ text: "Target Z Position", bold: true }})] }})]
                        }}),
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun(`${{data.inputs.kinematics_mode.target_z.toFixed(2)}} ${{data.length_unit_label}}`)] }})]
                        }})
                    ]
                }}),
                new TableRow({{
                    children: [
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun({{ text: "Position Priority", bold: true }})] }})]
                        }}),
                        new TableCell({{
                            borders: cellBorders,
                            width: {{ size: 4680, type: WidthType.DXA }},
                            children: [new Paragraph({{ children: [new TextRun(data.inputs.kinematics_mode.priority)] }})]
                        }})
                    ]
                }})
            ])
        ]
    }})
);

// Input Segments Table
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Input Segment Geometry", bold: true, size: 28 }})]
    }})
);

const inputSegmentRows = [
    new TableRow({{
        tableHeader: true,
        children: [
            new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "Segment #", bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Length (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Outer Radius (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Wall Thickness (${{data.length_unit_label}})`, bold: true }})] }})] }})
        ]
    }})
];

data.inputs.input_segments.forEach((seg, i) => {{
    inputSegmentRows.push(
        new TableRow({{
            children: [
                new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun(`${{i + 1}}`)] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.length.toFixed(2))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.outer_radius.toFixed(2))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 3120, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.wall_thickness.toFixed(2))] }})] }})
            ]
        }})
    );
}});

children.push(
    new Table({{
        columnWidths: [3120, 3120, 3120, 3120],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: inputSegmentRows
    }})
);

// Design Validation Section - Updated with all validation checks
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Design Validation", bold: true, size: 28 }})]
    }}),
    new Table({{
        columnWidths: [4680, 4680],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: [
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Perfect Incompressibility", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Incompressibility']) }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Thin Wall Assumption", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Thin Wall Assumption']) }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Arc Length Conservation", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Arc Length Conservation']) }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Segment Curvature", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Curvature']) }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Min Adjacent Angle Check", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Min Angle Check']) }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Final Position Segment Clipping", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: parseValidationText(data.validations['Segment Self-Crossing']) }})]
                    }})
                ]
            }})
        ]
    }})
);

// End Effector Position Section
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "End Effector Position", bold: true, size: 28 }})]
    }}),
    new Table({{
        columnWidths: [4680, 4680],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: [
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "X Position", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.end_effector[0].toFixed(3)}} ± ${{data.uncertainty.x_std.toFixed(3)}} ${{data.length_unit_label}}`)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Y Position", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.end_effector[1].toFixed(3)}} ${{data.length_unit_label}}`)] }})]
                    }})
                ]
            }}),
            new TableRow({{
                children: [
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun({{ text: "Z Position", bold: true }})] }})]
                    }}),
                    new TableCell({{
                        borders: cellBorders,
                        width: {{ size: 4680, type: WidthType.DXA }},
                        children: [new Paragraph({{ children: [new TextRun(`${{data.end_effector[2].toFixed(3)}} ± ${{data.uncertainty.z_std.toFixed(3)}} ${{data.length_unit_label}}`)] }})]
                    }})
                ]
            }})
        ]
    }})
);

// Transformation Matrix Section
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Transformation Matrix", bold: true, size: 28 }})]
    }})
);

// Create transformation matrix table
const matrixRows = [];

for (let i = 0; i < 4; i++) {{
    const cells = [];

    for (let j = 0; j < 4; j++) {{
        const value = data.final_transform[i][j];
        const formatted = Math.abs(value) < 0.0001 ? '0.0000' : value.toFixed(4);
        cells.push(
            new TableCell({{
                borders: cellBorders,
                width: {{ size: 1872, type: WidthType.DXA }},
                children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(formatted)] }})]
            }})
        );
    }}

    matrixRows.push(new TableRow({{ children: cells }}));
}}

children.push(
    new Table({{
        columnWidths: [2340, 2340, 2340, 2340],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: matrixRows
    }})
);

// Add visualization images if available
if (data.bellows_image) {{
    children.push(
        new Paragraph({{
            heading: HeadingLevel.HEADING_1,
            spacing: {{ before: 400, after: 200 }},
            children: [new TextRun({{ text: "Bellows Visualization", bold: true, size: 28 }})]
        }}),
        new Paragraph({{
            alignment: AlignmentType.CENTER,
            children: [
                new ImageRun({{
                    type: "png",
                    data: Buffer.from(data.bellows_image, 'base64'),
                    transformation: {{ width: 550, height: 367 }},
                    altText: {{ title: "Bellows Visualization", description: "3D visualization of bellows configuration", name: "BellowsViz" }}
                }})
            ]
        }})
    );
}}

if (data.workspace_image) {{
    children.push(
        new Paragraph({{
            heading: HeadingLevel.HEADING_1,
            spacing: {{ before: 400, after: 200 }},
            pageBreakBefore: true,
            children: [new TextRun({{ text: "Workspace Analysis", bold: true, size: 28 }})]
        }}),
        new Paragraph({{
            alignment: AlignmentType.CENTER,
            children: [
                new ImageRun({{
                    type: "png",
                    data: Buffer.from(data.workspace_image, 'base64'),
                    transformation: {{ width: 550, height: 367 }},
                    altText: {{ title: "Workspace Analysis", description: "Workspace boundary visualization", name: "WorkspaceViz" }}
                }})
            ]
        }})
    );
}}

if (data.tip_pressure_image) {{
    children.push(
        new Paragraph({{
            heading: HeadingLevel.HEADING_1,
            spacing: {{ before: 400, after: 200 }},
            children: [new TextRun({{ text: "Tip Position vs Pressure", bold: true, size: 28 }})]
        }}),
        new Paragraph({{
            alignment: AlignmentType.CENTER,
            children: [
                new ImageRun({{
                    type: "png",
                    data: Buffer.from(data.tip_pressure_image, 'base64'),
                    transformation: {{ width: 550, height: 367 }},
                    altText: {{ title: "Pressure Analysis", description: "Tip position versus applied pressure", name: "PressureViz" }}
                }})
            ]
        }})
    );
}}

// Segment Data Section
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        pageBreakBefore: true,
        children: [new TextRun({{ text: "Segment Data - Unpressurized", bold: true, size: 28 }})]
    }})
);

// Unpressurized segment table
const unpressurizedRows = [
    new TableRow({{
        tableHeader: true,
        children: [
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "#", bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Length (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `R_out (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Thickness (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `R_in (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `I (${{data.length_unit_label}}⁴)`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1338, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `L_pre (${{data.length_unit_label}})`, bold: true }})] }})] }})
        ]
    }})
];

data.segments.forEach((seg, i) => {{
    unpressurizedRows.push(
        new TableRow({{
            children: [
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun(`${{i + 1}}`)] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.length.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.radius_out.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.wall_thickness.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.radius_in.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1337, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.I.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1338, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.length_pre.toFixed(4))] }})] }})
            ]
        }})
    );
}});

children.push(
    new Table({{
        columnWidths: [1337, 1337, 1337, 1337, 1337, 1337, 1338],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: unpressurizedRows
    }})
);

// Pressurized segment table
children.push(
    new Paragraph({{
        heading: HeadingLevel.HEADING_1,
        spacing: {{ before: 400, after: 200 }},
        children: [new TextRun({{ text: "Segment Data - Pressurized", bold: true, size: 28 }})]
    }})
);

const pressurizedRows = [
    new TableRow({{
        tableHeader: true,
        children: [
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "#", bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Curvature (1/${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: `Rho (${{data.length_unit_label}})`, bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "Angle (°)", bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "Bend Strain", bold: true }})] }})] }}),
            new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, shading: {{ fill: "D5E8F0", type: ShadingType.CLEAR }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun({{ text: "Total Strain", bold: true }})] }})] }})
        ]
    }})
];

data.segments.forEach((seg, i) => {{
    pressurizedRows.push(
        new TableRow({{
            children: [
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.CENTER, children: [new TextRun(`${{i + 1}}`)] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.curvature.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.rho.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.arc_angle_deg.toFixed(2))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.bending_strain.toFixed(4))] }})] }}),
                new TableCell({{ borders: cellBorders, width: {{ size: 1560, type: WidthType.DXA }}, children: [new Paragraph({{ alignment: AlignmentType.RIGHT, children: [new TextRun(seg.total_strain.toFixed(4))] }})] }})
            ]
        }})
    );
}});

children.push(
    new Table({{
        columnWidths: [1560, 1560, 1560, 1560, 1560, 1560],
        margins: {{ top: 100, bottom: 100, left: 180, right: 180 }},
        rows: pressurizedRows
    }})
);

// Create document
const doc = new Document({{
    styles: {{
        default: {{
            document: {{ run: {{ font: "Arial", size: 22 }} }}
        }},
        paragraphStyles: [
            {{ 
                id: "Title", 
                name: "Title", 
                basedOn: "Normal",
                run: {{ size: 56, bold: true, color: "000000", font: "Arial" }},
                paragraph: {{ spacing: {{ before: 240, after: 120 }}, alignment: AlignmentType.CENTER }} 
            }},
            {{ 
                id: "Heading1", 
                name: "Heading 1", 
                basedOn: "Normal", 
                next: "Normal", 
                quickFormat: true,
                run: {{ size: 32, bold: true, color: "2E5090", font: "Arial" }},
                paragraph: {{ spacing: {{ before: 240, after: 120 }}, outlineLevel: 0 }} 
            }}
        ]
    }},
    sections: [{{
        properties: {{
            page: {{ margin: {{ top: 1440, right: 1440, bottom: 1440, left: 1440 }} }}
        }},
        children: children
    }}]
}});

// Generate and save document
const outputPath = __filename.replace('.js', '.docx');
Packer.toBuffer(doc).then(buffer => {{
    fs.writeFileSync(outputPath, buffer);
    console.log('Report generated successfully');
}}).catch(error => {{
    console.error('Error generating report:', error);
    process.exit(1);
}});
"""

    return js_code
