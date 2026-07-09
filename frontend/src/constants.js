// Demo credentials only, mirroring app/streamlit_app.py -- not real auth.
export const USERS = {
  hr_manager: { password: "hr2026", role: "HR Manager" },
  analyst: { password: "analyst2026", role: "Data Analyst" },
  admin: { password: "admin2026", role: "Admin" },
};

export const CATEGORICAL_OPTIONS = {
  BusinessTravel: ["Non-Travel", "Travel_Rarely", "Travel_Frequently"],
  Department: ["Human Resources", "Research & Development", "Sales"],
  EducationField: ["Human Resources", "Life Sciences", "Marketing", "Medical", "Other", "Technical Degree"],
  Gender: ["Female", "Male"],
  JobRole: [
    "Healthcare Representative", "Human Resources", "Laboratory Technician",
    "Manager", "Manufacturing Director", "Research Director",
    "Research Scientist", "Sales Executive", "Sales Representative",
  ],
  MaritalStatus: ["Divorced", "Married", "Single"],
  OverTime: ["No", "Yes"],
};
