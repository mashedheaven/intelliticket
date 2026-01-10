import unittest
import random
from prediction_utils import get_category_subcategory_resolutions, df  # Import the required function and dataset

class TestCategorySubcategoryResolution(unittest.TestCase):

    def test_get_category_subcategory_resolutions(self):
        # Test case 1: Valid input with known description
        # issue_description_1 = "The host is down on our monitoring solution"
        # result_1 = get_category_subcategory_resolutions(issue_description_1)
        # self.assertIsInstance(result_1, dict, "The result should be a dictionary.")
        # self.assertIn('category', result_1, "The result should contain the 'category' key.")
        # self.assertIn('subCategory', result_1, "The result should contain the 'subCategory' key.")
        # self.assertIn('resolutions', result_1, "The result should contain the 'resolutions' key.")
        # self.assertIsInstance(result_1['resolutions'], list, "The 'resolutions' should be a list.")
        # self.assertGreater(len(result_1['resolutions']), 0, "There should be at least one resolution.")
        
        # # Test case 2: Issue description with no matching category/subcategory
        # issue_description_2 = "This is a random issue with no matching category"
        # result_2 = get_category_subcategory_resolutions(issue_description_2)
        # self.assertIsInstance(result_2, dict, "The result should be a dictionary.")
        # self.assertEqual(result_2['resolutions'], ["No matching resolution found."], "The resolution should indicate no match.")
        
        # Test case 3: Empty issue description
        # issue_description_3 = ""
        # result_3 = get_category_subcategory_resolutions(issue_description_3)
        # self.assertIsInstance(result_3, dict, "The result should be a dictionary.")
        # self.assertEqual(result_3['resolutions'], ["No matching resolution found."], "The resolution should indicate no match.")
        
        # # Test case 4: Issue description that should match with multiple categories
        # issue_description_4 = "Unable to login due to forgotten password"
        # result_4 = get_category_subcategory_resolutions(issue_description_4)
        # self.assertIsInstance(result_4, dict, "The result should be a dictionary.")
        # self.assertIn('category', result_4, "The result should contain the 'category' key.")
        # self.assertIn('subCategory', result_4, "The result should contain the 'subCategory' key.")
        # self.assertIn('resolutions', result_4, "The result should contain the 'resolutions' key.")
        # self.assertGreater(len(result_4['resolutions']), 0, "There should be at least one resolution.")

        # Test case 5: Issue description that should match with multiple categories
        issue_description_5 = "The host is down on our monitoring solution"
        result_5 = get_category_subcategory_resolutions(issue_description_5)
        print(result_5)
        self.assertIsInstance(result_5, dict, "The result should be a dictionary.")
        self.assertIn('category', result_5, "The result should contain the 'category' key.")
        self.assertIn('subCategory', result_5, "The result should contain the 'subCategory' key.")
        self.assertIn('resolutions', result_5, "The result should contain the 'resolutions' key.")
        self.assertGreater(len(result_5['resolutions']), 0, "There should be at least one resolution.")
        
if __name__ == "__main__":
    unittest.main()
