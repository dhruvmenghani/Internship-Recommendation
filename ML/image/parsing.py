import cv2
import pytesseract
import re
import os

SKILL_LIST = [
    # Programming Languages
    'python', 'java', 'javascript', 'cpp', 'csharp', 'kotlin', 'swift', 'typescript', 'solidity', 'algorithms',
    
    # Web Technologies  
    'html', 'css', 'react', 'angular', 'vue', 'vuejs', 'nodejs', 'django', 'flask', 'spring', 'bootstrap', 
    'sass', 'webpack', 'rest_api', 'rest_apis', 'xml',
    
    # Mobile Development
    'android_studio', 'ios_sdk', 'react_native', 'flutter', 'xcode', 'mobile_gaming',
    
    # Databases & Data
    'sql', 'mysql', 'postgresql', 'mongodb', 'oracle', 'redis', 'database_design', 'query_optimization',
    'data_analysis', 'data_collection', 'data_modeling', 'data_structures', 'data_visualization', 
    'data_warehousing', 'data_interpretation', 'etl', 'ssis',
    
    # Cloud & DevOps
    'aws', 'azure', 'google_cloud', 'google_ads', 'google_analytics', 'docker', 'kubernetes', 'jenkins', 
    'terraform', 'ansible', 'cicd', 'git', 'ec2', 's3', 'lambda', 'serverless', 'cloud_architecture',
    'edge_computing', 'firebase', 'monitoring', 'backup_recovery',
    
    # Data Science & ML
    'machine_learning', 'jupyter', 'pandas', 'numpy', 'tensorflow', 'pytorch', 'keras', 'opencv', 
    'computer_vision', 'scikit_learn', 'scikitlearn', 'nltk', 'statistics', 'statistical_analysis',
    'analytics', 'ab_testing', 'hypothesis_testing', 'qualitative_research', 'quantitative_research',
    
    # Design & Creative
    'ui_design', 'ux_design', 'figma', 'sketch', 'adobe_xd', 'photoshop', 'illustrator', 'graphic_design',
    'video_editing', 'animation', 'photography', '3d_modeling', 'adobe_creative_suite', 'after_effects',
    'final_cut_pro', 'premiere', 'canva', 'indesign', 'video_production', 'audio_editing', 'audio_production',
    'visual_effects', 'visual_storytelling', 'wireframing', 'prototyping', 'layout_design', 'typography',
    'color_theory', 'lighting', 'camera_operation', 'packaging_design', 'print_design', 'logo_design',
    'brand_management', 'brand_strategy', 'brand_guidelines', 'brand_voice', 'branding', 'design_software',
    'digital_design', 'creative_strategy', 'creative_thinking', 'creative_writing',
    
    # Business & Analytics
    'excel', 'powerbi', 'tableau', 'business_analysis', 'market_research', 'financial_modeling',
    'project_management', 'agile', 'scrum', 'business_intelligence', 'market_analysis', 'spss',
    'report_writing', 'reporting', 'accounting', 'bloomberg_terminal', 'budgeting', 'financial_markets',
    'financial_planning', 'financial_reporting', 'investment_analysis', 'risk_management', 'risk_assessment',
    'compliance', 'audit', 'cost_analysis', 'cash_flow_analysis', 'credit_analysis', 'valuation',
    'treasury_operations', 'tax_planning', 'competitive_analysis', 'trend_analysis', 'kpi_development',
    'dashboard_creation', 'stakeholder_management', 'roadmap_planning', 'strategic_planning', 
    'product_strategy', 'process_analysis', 'process_improvement', 'workflow_optimization',
    'resource_planning', 'pipeline_management', 'vendor_management', 'supply_chain_management',
    'inventory_management', 'logistics', 'quality_control', 'performance_measurement',
    
    # Marketing & Sales
    'digital_marketing', 'email_marketing', 'content_marketing', 'social_media', 'seo', 'facebook_ads',
    'content_creation', 'content_strategy', 'content_writing', 'content_development', 'content_planning',
    'copywriting', 'blogging', 'social_media_writing', 'storytelling', 'campaign_management',
    'marketing_automation', 'lead_generation', 'sales_funnel', 'sales_strategy', 'sales_forecasting',
    'cold_calling', 'negotiation', 'closing_techniques', 'territory_management', 'customer_relationship',
    'customer_analysis', 'customer_retention', 'customer_segmentation', 'customer_service', 'crm',
    'salesforce', 'relationship_building', 'media_planning', 'influencer_outreach', 'press_release_writing',
    'public_relations', 'editorial_calendar', 'brand_voice', 'visual_communication',
    
    # Testing & Quality
    'selenium', 'automation_testing', 'manual_testing', 'api_testing', 'performance_testing', 
    'performance_tuning', 'regression_testing', 'test_cases', 'testng', 'bug_tracking', 'jira',
    'security_auditing', 'incident_response',
    
    # Security & Networking
    'network_security', 'ethical_hacking', 'penetration_testing', 'firewall', 'vpn', 'cisco', 'ccna',
    'network_monitoring', 'network_protocols', 'tcpip', 'routing', 'switching', 'wireless_communication',
    'cryptography', 'defi', 'ethereum', 'nfts', 'smart_contracts', 'web3js', 'truffle', 'ganache',
    
    # HR & Management
    'recruitment', 'interviewing', 'interview_techniques', 'employee_relations', 'employee_engagement',
    'performance_management', 'training_development', 'talent_management', 'workforce_planning',
    'hris', 'labor_law', 'benefits_administration', 'compensation_planning', 'diversity_inclusion',
    'conflict_resolution', 'organizational_behavior', 'policy_development', 'team_coordination',
    
    # Soft Skills
    'communication', 'problem_solving', 'presentation_skills', 'leadership', 'teamwork', 'time_management',
    'customer_service', 'administrative_skills', 'proofreading', 'writing', 'technical_writing',
    'academic_writing', 'grant_writing', 'script_writing', 'documentation', 'research', 'research_ethics',
    'research_methodology', 'literature_review', 'event_planning',
    
    # Hardware & Embedded
    'microcontrollers', 'embedded_systems', 'embedded_programming', 'arduino', 'raspberry_pi', 'sensors',
    'sensor_integration', 'control_systems', 'mechatronics', 'path_planning', 'ros', 'mqtt',
    'physics_engine', 'cc',
    
    # Gaming & Entertainment
    'game_design', 'unity', 'unreal_engine', 'vrar', 'broadcasting', 'postproduction', 'editing',
    'focus_groups', 'user_research',
    
    # Other Technical & Specialized
    'linux', 'oop', 'dsa', 'troubleshooting', 'performance_tuning', 'survey_design', 'sampling_techniques',
    'account_management', 'competitive_programming', 'academic_writing',
    
    # Non-Technical/Trades & Manual Skills
    'carpentry', 'woodworking', 'welding', 'plumbing', 'electrical_work', 'hvac', 'masonry', 'roofing',
    'painting', 'construction', 'landscaping', 'gardening', 'farming', 'agriculture', 'animal_care',
    'veterinary_care', 'cooking', 'baking', 'culinary_arts', 'food_service', 'bartending', 'catering',
    'housekeeping', 'cleaning', 'maintenance', 'repair', 'automotive_repair', 'mechanic', 'machining',
    'metalworking', 'blacksmithing', 'pottery', 'ceramics', 'jewelry_making', 'tailoring', 'sewing',
    'fashion_design', 'textile_work', 'upholstery', 'furniture_making', 'cabinet_making', 'flooring',
    'tiling', 'drywall', 'demolition', 'excavation', 'crane_operation', 'forklift_operation',
    'truck_driving', 'delivery', 'warehouse', 'shipping_receiving', 'inventory', 'retail', 'cashier',
    'sales_associate', 'customer_support', 'receptionist', 'data_entry', 'filing', 'bookkeeping',
    'janitorial', 'security', 'childcare', 'eldercare', 'healthcare_aide', 'nursing_aide', 'therapy_aide',
    'fitness_training', 'personal_training', 'coaching', 'teaching', 'tutoring', 'music_instruction',
    'dance_instruction', 'art_instruction', 'sports_coaching', 'lifeguarding', 'first_aid', 'cpr',
    'massage_therapy', 'hair_styling', 'cosmetology', 'nail_care', 'esthetics', 'barbering',
    'locksmithing', 'glazing', 'window_installation', 'insulation', 'pest_control', 'tree_care',
    'snow_removal', 'pool_maintenance', 'appliance_repair', 'handyman', 'general_labor'
]




def is_likely_resume(text):
    """Check if the extracted text is likely from a resume"""
    text_lower = text.lower()
    
    resume_keywords = [
        'education', 'experience', 'skills', 'projects', 'objective', 'summary',
        'achievements', 'certifications', 'internship', 'university', 'college',
        'degree', 'bachelor', 'master', 'gpa', 'cgpa', 'resume', 'cv',
        'email', 'phone', 'linkedin', 'github', 'portfolio'
    ]

    professional_terms = [
        'software', 'developer', 'engineer', 'analyst', 'manager', 'intern',
        'programming', 'development', 'project', 'team', 'leadership',
        'communication', 'problem solving'
    ]

    keyword_matches = sum(1 for keyword in resume_keywords if keyword in text_lower)
    professional_matches = sum(1 for term in professional_terms if term in text_lower)
    
    return (len(text.strip()) > 50 and 
            (keyword_matches >= 2 or professional_matches >= 3))



def preprocess_image(img_path):
    img = cv2.imread(img_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2
    )
    return thresh


def extract_text_from_image(img):
    text = pytesseract.image_to_string(img)
    return text


def extract_skills(text, skill_list):
    found_skills = [skill for skill in skill_list if skill.lower() in text.lower()]
    return found_skills if found_skills else None


def extract_gpa(text):
    pattern = r"(?i)\b(?:GPA|CGPA|C\.G\.P\.A|G\.P\.A)\s*[:\-]?\s*(\d+(?:\.\d{1,2})?)\s*(?:[\/]\s*(\d{1,2}))?"
    match = re.search(pattern, text)
    if match:
        return {
            "raw": match.group(0),
            "gpa": match.group(1),
            "denominator": match.group(2) if match.group(2) else None,
        }
    return None


def extract_academic_year(text):
    match = re.search(r"(20\d{2}\s*[-]\s*20\d{2})", text)
    return match.group(1) if match else None


def parse_resume(img_path):
    processed_img = preprocess_image(img_path)
    text = extract_text_from_image(processed_img)

    skills = extract_skills(text, SKILL_LIST)
    gpa = extract_gpa(text)
    year = extract_academic_year(text)

    if skills is None:
        skills = ["Communication", "Problem Solving", "Teamwork"]

    if gpa is None:
        gpa = {"raw": "Default GPA", "gpa": "7.5", "denominator": "10"}

    if year is None:
        year = "2022-2026"

    return {"skills": skills, "gpa": gpa, "academic_year": year}


def predict(img_path="Screenshot 2025-09-15 173216.png"):
    try:
        if os.path.exists(img_path):
            result = parse_resume(img_path)
            return result
        else:
            return None
    except Exception:
        return None


def test_defaults():
    empty_text = ""

    test_skills = extract_skills(
        empty_text, ["python", "java", "cpp", "sql", "machine_learning", "communication", "excel"]
    )
    test_gpa = extract_gpa(empty_text)
    test_year = extract_academic_year(empty_text)

    default_skills = (
        ["Communication", "Problem Solving", "Teamwork"]
        if test_skills is None
        else test_skills
    )
    default_gpa = (
        {"raw": "Default GPA", "gpa": "7.5", "denominator": "10"}
        if test_gpa is None
        else test_gpa
    )
    default_year = "2022-2026" if test_year is None else test_year

    return {"skills": default_skills, "gpa": default_gpa, "academic_year": default_year}
