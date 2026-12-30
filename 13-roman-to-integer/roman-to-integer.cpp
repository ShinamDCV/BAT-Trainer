class Solution {
public:
    int romanToInt(string s) {
        
        int ans=0;

        for (int i = s.length()-1; i > -1; i--)
        {
            switch (s[i])
            {
                case 'I':
                {
                    if (ans<5) ans += 1;
                    else ans -= 1;
                    break;

                }
                case 'V':
                {
                    ans += 5;
                    break;
                }
                case 'X':
                {
                    if (ans<50) ans += 10;
                    else ans -= 10;
                    break;
                }
                case 'L':
                {
                    ans += 50;
                    break;
                }
                case 'C':
                {
                    if (ans<500) ans += 100;
                    else ans -= 100;
                    break;
                }
                case 'D':
                {
                    ans += 500;
                    break;
                }
                case 'M':
                {
                    ans  += 1000;
                    break;
                }
            }
        }

        return ans;
        //Leetsync test
    }
};