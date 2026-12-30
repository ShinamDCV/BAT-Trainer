class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        int n=nums.size();

        unordered_map<int, int> mp;
        vector<int> ans(2);

        for (int i=0; i<nums.size(); i++)
        {
            int a = nums[i];

            if (mp.find(target - a) != mp.end())
            {
                cout<<"pair found";
                ans[0] = mp[target-a];
                ans[1] = i;
                break;
            }
            mp[a]=i;
        }

        return ans;
        //test
        
    }
};