import "../styles/ProgressStepper.css";

function ProgressStepper({ currentStep }) {

    const steps = [

        "Scraping Product",

        "Extracting Information",

        "Classifying Product",

        "Loading Rules",

        "Checking Compliance",

        "Generating Report"

    ];

    return (

        <div className="stepper">

            {steps.map((step, index) => (

                <div
                    key={index}
                    className={`step ${
                        index < currentStep
                            ? "completed"
                            : index === currentStep
                            ? "active"
                            : ""
                    }`}
                >

                    <div className="step-number">

                        {index < currentStep ? "✓" : index + 1}

                    </div>

                    <span>{step}</span>

                </div>

            ))}

        </div>

    );

}

export default ProgressStepper;